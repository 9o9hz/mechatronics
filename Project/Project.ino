/*
  시리얼 모니터 사용법 | 115200 baud, 줄 끝은 '새 줄'
  ZERO       정지한 헤드의 현재 방향을 0°로 지정한다. 성공하면 #ZERO,OK가 뜬다.
  MOVE 60    고정핀을 60° 구멍에 손으로 꽂고 입력한다. 숫자는 핀 표시각이며 모터는 좌우 −60° → +60°를 스캔한다.
  핀 표시각(위에서 아래): 60, 45, 30, 15, 0, -15, -30 (°). 측정 순서는 자유다. MOVE만 입력하면 각도를 생략한다.
  STATIC     정지 상태에서 전체 센서를 STATIC_MS 동안 기록한다.
  IMU 5      5초 동안 time(ms), gx·gy·gz(°/s), ax·ay·az(g)를 출력한다.
  ENCODER 10 10초 동안 time(ms), N(count)를 출력한다.
  HC 10      10초 동안 time(ms), echo_us(µs), echo_ok(0/1), distance(cm)를 출력한다.
  단독 측정은 명령 뒤 숫자(초)를 바꾼다. STOP은 중단, INFO는 직전 MOVE·STATIC의 측정 조건을 출력한다.
  코랩에는 각 측정의 첫 줄(#CFG)부터 마지막 데이터까지 복사한다. 첫 줄의 모터·센서 설정이 자동 적용된다.
  MOVE·STATIC의 열 순서는 시간, 자이로 3축, 가속도 3축, 엔코더, 왕복 시간, 수신 여부, 거리다.
  각 숫자 뒤 괄호에 단위가 붙는다. echo_ok는 수신 1, 미수신 0이며 미수신 시 왕복 시간과 거리는 빈칸이다.
  아래 '조정 가능'에서 속도·가감속, 측정·대기 시간, 초음파 발사 간격·음속을 바꾸고 다시 업로드한다.
*/
#include <Arduino.h>
#include <SoftwareSerial.h>
#include <Wire.h>
#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

// 조정 가능
constexpr float POS_MAX_RPM = 1.0f;           // (rpm) 이동 중 최대 회전속도
constexpr uint32_t POS_ACCEL = 1400;           // (count/s²) 출발 가속도
constexpr uint32_t POS_DECEL = 1400;           // (count/s²) 도착 감속도
constexpr uint32_t SAMPLE_MS = 60;             // (ms) 기록 간격, 60~200
constexpr uint32_t REST_MS = 2000;             // (ms) 시작각에서 정지 측정하는 시간
constexpr uint32_t STATIC_MS = 10000;          // (ms) STATIC 전체 측정 시간
constexpr uint32_t SETTLE_MS = 240;            // (ms) 목표각에서 안정 여부를 확인하는 시간
constexpr uint32_t TAIL_MS = 400;              // (ms) 스캔 종료 후 추가 기록 시간
constexpr uint16_t SONAR_EVERY_N_FRAMES = 1;   // (frame/ping) 초음파 한 번당 프레임 수
constexpr uint16_t SOUND_SPEED_M_S = 343;      // (m/s) 거리 환산에 쓰는 음속
constexpr uint32_t ECHO_TIMEOUT_US = 30000;    // (µs) 에코 최대 대기 시간

// 프로젝트 고정값
constexpr float START_DEG = -60.0f;            // (°) 스캔 시작각
constexpr float END_DEG = 60.0f;               // (°) 스캔 끝각
constexpr float ARRIVE_TOL_DEG = 1.0f;         // (°) 도착 허용 오차
constexpr float COUNTS_PER_REV = 2800.0f;      // (count/rev) 출력축 한 바퀴의 엔코더 카운트
static_assert(START_DEG == -60.0f && END_DEG == 60.0f && ARRIVE_TOL_DEG == 1.0f &&
              COUNTS_PER_REV == 2800.0f, "Fixed project angles, tolerance and encoder calibration");

constexpr uint8_t ADDRESS = 0x80;              // (주소) RoboClaw 패킷 주소
constexpr uint8_t TRIG = 9, ECHO = 8;          // (핀 번호) 초음파 트리거, 에코
constexpr uint32_t REPLY_US = 14000;           // (µs) RoboClaw 응답 대기 시간
static_assert(POS_MAX_RPM > 0 && POS_MAX_RPM <= 100 &&
              POS_MAX_RPM * COUNTS_PER_REV >= 60 && POS_ACCEL > 0 && POS_DECEL > 0, "Check drive settings");
static_assert(SAMPLE_MS >= 60 && SAMPLE_MS <= 200 && REST_MS >= 3 * SAMPLE_MS && REST_MS <= 60000 &&
              SONAR_EVERY_N_FRAMES > 0 && SOUND_SPEED_M_S > 0 && ECHO_TIMEOUT_US > 0 &&
              ECHO_TIMEOUT_US <= SAMPLE_MS * 1000UL && STATIC_MS >= SAMPLE_MS && STATIC_MS <= 300000UL,
              "Check sampling settings");

SoftwareSerial controller(10, 11);
enum Phase { IDLE, TO_START, AT_START, SCANNING, AT_END, STATIC_LOG, IMU_LOG, ENCODER_LOG, HC_LOG };
Phase phase = IDLE;
uint8_t imuAddr = 0;
bool zeroSet = false, stopUnconfirmed = false, sweep = false, haveLog = false;
uint32_t stopAttemptMs, lastSampleMs, logStartMs, rows, legStartMs, legTimeoutMs;
uint32_t progressMs, arrivalMs, tailStartMs;
bool settling = false;
int32_t goalN, originN, previousN;
bool originValid;
float originAngle;
float bestError;
int32_t cmdUs, stopUs, reachedUs;
const __FlashStringHelper *completion;
constexpr int16_t NO_PIN_DEG = -999;
int16_t currentPinDeg = NO_PIN_DEG;
uint32_t sensorDurationMs;
char input[32];
uint8_t used = 0;
bool overflowed = false;

uint16_t crcByte(uint16_t crc, uint8_t value) {
  crc ^= (uint16_t)value << 8;
  for (uint8_t i = 0; i < 8; ++i)
    crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1;
  return crc;
}

bool busReady() {
  return !stopUnconfirmed || millis() - stopAttemptMs >= 1250;
}

bool readBytes(uint8_t *buffer, uint8_t size) {
  uint32_t started = micros();
  for (uint8_t i = 0; i < size; ++i) {
    while (!controller.available()) {
      if (micros() - started >= REPLY_US) return false;
    }
    buffer[i] = (uint8_t)controller.read();
  }
  return true;
}

bool sendPacket(uint8_t command, const uint8_t *data, uint8_t size) {
  if (!busReady()) return false;
  while (controller.available()) controller.read();
  uint16_t crc = crcByte(crcByte(0, ADDRESS), command);
  controller.write(ADDRESS);
  controller.write(command);
  for (uint8_t i = 0; i < size; ++i) {
    crc = crcByte(crc, data[i]);
    controller.write(data[i]);
  }
  controller.write((uint8_t)(crc >> 8));
  controller.write((uint8_t)crc);
  uint8_t ack;
  return readBytes(&ack, 1) && ack == 0xff;
}

bool readEncoder(int32_t &count) {
  if (!busReady()) return false;
  while (controller.available()) controller.read();
  controller.write(ADDRESS);
  controller.write((uint8_t)16);
  uint8_t data[7];
  if (!readBytes(data, 7)) return false;
  uint16_t crc = crcByte(crcByte(0, ADDRESS), 16);
  for (uint8_t i = 0; i < 5; ++i) crc = crcByte(crc, data[i]);
  if (crc != (((uint16_t)data[5] << 8) | data[6])) return false;
  uint32_t value = 0;
  for (uint8_t i = 0; i < 4; ++i) value = (value << 8) | data[i];
  count = (int32_t)value;
  return true;
}

bool stopMotor() {
  const uint8_t zero = 0;
  if (!busReady()) return false;
  stopUnconfirmed = !sendPacket(0, &zero, 1);
  stopAttemptMs = millis();
  if (stopUnconfirmed) zeroSet = false;
  return !stopUnconfirmed;
}

void finish(const __FlashStringHelper *status) {
  if (sweep && haveLog && cmdUs >= 0 && stopUs < 0)
    stopUs = (int32_t)((millis() - logStartMs) * 1000UL);
  bool stopped = stopMotor();
  completion = stopped ? status : F("fault");
  phase = IDLE;
  if (!stopped) Serial.println(F("#FAULT,stop_unconfirmed"));
}

void fault(const __FlashStringHelper *reason) {
  zeroSet = false;
  finish(F("fault"));
  Serial.print(F("#FAULT,")); Serial.println(reason);
}

bool readRegs(uint8_t addr, uint8_t reg, uint8_t *data, uint8_t n) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(addr, n) != n) {
    while (Wire.available()) Wire.read();
    return false;
  }
  for (uint8_t i = 0; i < n; ++i) data[i] = Wire.read();
  return true;
}

bool writeReg(uint8_t addr, uint8_t reg, uint8_t val) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.write(val);
  return Wire.endTransmission() == 0;
}

uint8_t setupImu() {
  for (uint8_t a = 0x68; a <= 0x69; ++a) {
    uint8_t id;
    if (!readRegs(a, 0x75, &id, 1) || id != 0x71 || !writeReg(a, 0x6b, 1)) continue;
    delay(100);
    if (writeReg(a,0x1a,3) && writeReg(a,0x19,9) && writeReg(a,0x1b,0) &&
        writeReg(a,0x1c,0) && writeReg(a,0x1d,3)) return a;
  }
  return 0;
}

void put32(uint8_t *p, uint32_t n) {
  for (int8_t i = 3; i >= 0; --i) { p[i] = (uint8_t)n; n >>= 8; }
}

int32_t countsAt(float deg) { return lroundf(deg * COUNTS_PER_REV / 360.0f); }
float degreesAt(int32_t count) { return count * (360.0f / COUNTS_PER_REV); }

void setZero() {
  zeroSet = false;
  int32_t before, after, check;
  if (!stopMotor() || !readEncoder(before)) { fault(F("zero_stop_or_encoder")); return; }
  delay(150);
  if (!readEncoder(after) || fabs((float)after - before) > 1) {
    Serial.println(F("#ERR,hold_still_then_ZERO")); return;
  }
  const uint8_t zero[4] = {0,0,0,0};
  if (!sendPacket(22, zero, 4) || !readEncoder(check) || check < -1 || check > 1) {
    fault(F("zero_failed")); return;
  }
  zeroSet = true;
  Serial.println(F("#ZERO,OK"));
}

bool startLeg(float deg, int32_t from) {
  goalN = countsAt(deg);
  uint32_t speed = lroundf(POS_MAX_RPM * COUNTS_PER_REV / 60.0f);
  uint8_t packet[17];
  put32(packet, POS_ACCEL); put32(packet + 4, speed);
  put32(packet + 8, POS_DECEL); put32(packet + 12, (uint32_t)goalN);
  packet[16] = 1;
  legStartMs = progressMs = millis();
  bestError = fabs((float)goalN - from);
  previousN = from;
  settling = false;
  float seconds = bestError / speed + (float)speed / POS_ACCEL + (float)speed / POS_DECEL;
  legTimeoutMs = (uint32_t)min(120000.0f, 3000.0f + 2000.0f * seconds);
  if (!sendPacket(65, packet, sizeof(packet))) { fault(F("position_command")); return false; }
  return true;
}

bool checkLeg(int32_t count) {
  uint32_t now = millis();
  float error = fabs((float)goalN - count);
  float tol = ARRIVE_TOL_DEG * COUNTS_PER_REV / 360.0f;
  if (error > bestError + 3 * tol || fabs(degreesAt(count)) > 60.0f + 3 * ARRIVE_TOL_DEG) {
    fault(F("direction_or_limit")); return false;
  }
  if (error < bestError) { bestError = error; progressMs = now; }
  if (now - legStartMs > legTimeoutMs || (error > tol && now - progressMs > 2000)) {
    fault(F("position_timeout")); return false;
  }
  if (error <= tol && fabs((float)count - previousN) <= 1) {
    if (!settling) { settling = true; arrivalMs = now; }
  } else {
    settling = false;
  }
  previousN = count;
  return settling && now - arrivalMs >= SETTLE_MS;
}

void printSettings(const __FlashStringHelper *modeName, uint32_t durationMs) {
  Serial.print(F("#CFG,mode=")); Serial.print(modeName);
  if (sweep && currentPinDeg != NO_PIN_DEG && phase == AT_START) {
    Serial.print(F(",PIN_DEG=")); Serial.print(currentPinDeg); Serial.print(F("(°)"));
  }
  Serial.print(F(",POS_MAX_RPM=")); Serial.print(POS_MAX_RPM, 5); Serial.print(F("(rpm)"));
  Serial.print(F(",POS_ACCEL=")); Serial.print(POS_ACCEL); Serial.print(F("(count/s²)"));
  Serial.print(F(",POS_DECEL=")); Serial.print(POS_DECEL); Serial.print(F("(count/s²)"));
  Serial.print(F(",SAMPLE_MS=")); Serial.print(SAMPLE_MS); Serial.print(F("(ms)"));
  Serial.print(F(",REST_MS=")); Serial.print(REST_MS); Serial.print(F("(ms)"));
  Serial.print(F(",STATIC_MS=")); Serial.print(STATIC_MS); Serial.print(F("(ms)"));
  Serial.print(F(",SETTLE_MS=")); Serial.print(SETTLE_MS); Serial.print(F("(ms)"));
  Serial.print(F(",TAIL_MS=")); Serial.print(TAIL_MS); Serial.print(F("(ms)"));
  Serial.print(F(",SONAR_EVERY_N_FRAMES=")); Serial.print(SONAR_EVERY_N_FRAMES); Serial.print(F("(frame/ping)"));
  Serial.print(F(",SOUND_SPEED_M_S=")); Serial.print(SOUND_SPEED_M_S); Serial.print(F("(m/s)"));
  Serial.print(F(",ECHO_TIMEOUT_US=")); Serial.print(ECHO_TIMEOUT_US); Serial.print(F("(µs)"));
  Serial.print(F(",START_DEG=")); Serial.print(START_DEG, 5); Serial.print(F("(°)"));
  Serial.print(F(",END_DEG=")); Serial.print(END_DEG, 5); Serial.print(F("(°)"));
  Serial.print(F(",ARRIVE_TOL_DEG=")); Serial.print(ARRIVE_TOL_DEG, 5); Serial.print(F("(°)"));
  Serial.print(F(",COUNTS_PER_REV=")); Serial.print(COUNTS_PER_REV, 5); Serial.print(F("(count/rev)"));
  if (durationMs) {
    Serial.print(F(",DURATION_MS=")); Serial.print(durationMs); Serial.print(F("(ms)"));
  }
  Serial.write('\n');
}

void printHeader(bool imu, bool encoder, bool sonar) {
  Serial.print(F("time(ms)"));
  if (imu) Serial.print(F(",gx(°/s),gy(°/s),gz(°/s),ax(g),ay(g),az(g)"));
  if (encoder) Serial.print(F(",N(count)"));
  if (sonar) Serial.print(F(",echo_us(µs),echo_ok(0/1),distance(cm)"));
  Serial.write('\n');
}

void beginLog(int32_t count, bool valid) {
  originN = count; originValid = valid;
  originAngle = valid && zeroSet ? degreesAt(count) : (sweep ? START_DEG : 0);
  rows = 0; cmdUs = stopUs = reachedUs = -1;
  haveLog = true; completion = NULL;
  printSettings(sweep ? F("MOVE") : F("STATIC"), 0);
  printHeader(true, true, true);
  logStartMs = millis(); lastSampleMs = logStartMs - SAMPLE_MS;
}

int16_t axis(const uint8_t *p) { return (int16_t)(((uint16_t)p[0] << 8) | p[1]); }
void col() { Serial.write(','); }

uint32_t readEcho() {
  digitalWrite(TRIG, HIGH); delayMicroseconds(10); digitalWrite(TRIG, LOW);
  return pulseIn(ECHO, HIGH, ECHO_TIMEOUT_US);
}

void printImu(const uint8_t *buf, bool imuOK) {
  for (uint8_t i = 0; i < 3; ++i) {
    col();
    if (imuOK) { Serial.print(axis(buf + 8 + 2*i) / 131.0f, 4); Serial.print(F("(°/s)")); }
  }
  for (uint8_t i = 0; i < 3; ++i) {
    col();
    if (imuOK) { Serial.print(axis(buf + 2*i) / 16384.0f, 5); Serial.print(F("(g)")); }
  }
}

void printEcho(uint32_t echo, bool fire) {
  col(); if (echo) { Serial.print(echo); Serial.print(F("(µs)")); }
  col(); if (fire) Serial.print(echo ? F("1(0/1)") : F("0(0/1)"));
  col(); if (echo) { Serial.print(echo * (SOUND_SPEED_M_S / 20000.0f), 3); Serial.print(F("(cm)")); }
}

void printCount(int32_t count) { Serial.print(count); Serial.print(F("(count)")); }
void printTime(uint32_t timeMs) { Serial.print(timeMs); Serial.print(F("(ms)")); }

void logRow(uint32_t timeMs, int32_t count, bool encOK) {
  uint8_t buf[14];
  bool imuOK = imuAddr && readRegs(imuAddr, 0x3b, buf, sizeof(buf));
  bool fire = rows % SONAR_EVERY_N_FRAMES == 0;
  uint32_t echo = fire ? readEcho() : 0;
  printTime(timeMs);
  printImu(buf, imuOK);
  col(); if (encOK) printCount(count);
  printEcho(echo, fire);
  Serial.write('\n'); ++rows;
}

bool singleSensorActive() {
  return phase == IMU_LOG || phase == ENCODER_LOG || phase == HC_LOG;
}

void sampleSingleSensor(uint32_t now) {
  uint32_t elapsed = now - logStartMs;
  if (elapsed >= sensorDurationMs) { phase = IDLE; return; }
  uint32_t interval = phase == HC_LOG ? SAMPLE_MS * SONAR_EVERY_N_FRAMES : SAMPLE_MS;
  if (now - lastSampleMs < interval) return;
  lastSampleMs = now;
  printTime(elapsed);
  if (phase == IMU_LOG) {
    uint8_t buf[14];
    bool ok = imuAddr && readRegs(imuAddr, 0x3b, buf, sizeof(buf));
    printImu(buf, ok);
  } else if (phase == ENCODER_LOG) {
    int32_t count;
    col(); if (readEncoder(count)) printCount(count);
  } else {
    printEcho(readEcho(), true);
  }
  Serial.write('\n');
}

void printInfo() {
  if (!haveLog || phase != IDLE || completion == NULL) { Serial.println(F("#ERR,no_finished_log")); return; }
  Serial.print(sweep ? F("#RUN,sweep,") : F("#RUN,static,"));
  Serial.print(rows); Serial.print(F("(row),"));
  Serial.print(COUNTS_PER_REV, 4); Serial.print(F("(count/rev),1(sign),"));
  Serial.print(originAngle, 5); Serial.print(F("(°)"));
  col(); if (originValid) printCount(originN);
  col(); if (cmdUs >= 0) { Serial.print(cmdUs); Serial.print(F("(µs)")); }
  col(); if (stopUs >= 0) { Serial.print(stopUs); Serial.print(F("(µs)")); }
  col(); if (reachedUs >= 0) { Serial.print(reachedUs); Serial.print(F("(µs)")); }
  col(); Serial.print(sweep ? POS_MAX_RPM : 0, 4); Serial.print(F("(rpm)"));
  col(); Serial.print(sweep ? END_DEG : 0, 4); Serial.print(F("(°)"));
  col(); Serial.print(SONAR_EVERY_N_FRAMES); Serial.print(F("(frame/ping)"));
  col(); Serial.print(SOUND_SPEED_M_S); Serial.print(F("(m/s),0(cm),"));
  Serial.print(ECHO_TIMEOUT_US * (SOUND_SPEED_M_S / 20000.0f), 4); Serial.print(F("(cm)"));
  col(); Serial.println(completion);
}

void commandWithPin(const char *cmd, int16_t pinDeg) {
  if (!strcmp(cmd,"INFO")) { printInfo(); return; }
  if (!strcmp(cmd,"STOP")) {
    if (singleSensorActive()) phase = IDLE;
    else if (phase != IDLE) finish(F("stopped"));
    else if (!stopMotor()) Serial.println(F("#FAULT,stop_unconfirmed"));
    return;
  }
  if (phase != IDLE) { Serial.println(F("#ERR,busy")); return; }
  if (!strcmp(cmd,"ZERO")) { setZero(); return; }
  int32_t count = 0;
  if (!strcmp(cmd,"STATIC")) {
    sweep = false; currentPinDeg = NO_PIN_DEG; bool valid = readEncoder(count);
    phase = STATIC_LOG; beginLog(count, valid); return;
  }
  if (strcmp(cmd,"MOVE") && strcmp(cmd,"SWEEP")) { Serial.println(F("#ERR,unknown_command")); return; }
  if (!zeroSet) { Serial.println(F("#ERR,send_ZERO_first")); return; }
  haveLog = false; sweep = true; currentPinDeg = pinDeg;
  const uint8_t watchdog = 10;
  if (!sendPacket(14, &watchdog, 1) || !readEncoder(count)) { fault(F("controller")); return; }
  if (fabs(degreesAt(count)) > 60.0f + 3 * ARRIVE_TOL_DEG) { fault(F("outside_scan_range")); return; }
  if (startLeg(START_DEG, count)) { phase = TO_START; lastSampleMs = millis() - SAMPLE_MS; }
}

void command(const char *cmd) { commandWithPin(cmd, NO_PIN_DEG); }

void handleLine(char *line) {
  char *cursor = NULL;
  char *name = strtok_r(line, " \t", &cursor);
  if (!name) return;
  char *secondsText = strtok_r(NULL, " \t", &cursor);
  Phase selected = IDLE;
  if (!strcmp(name, "IMU")) selected = IMU_LOG;
  else if (!strcmp(name, "ENCODER")) selected = ENCODER_LOG;
  else if (!strcmp(name, "HC")) selected = HC_LOG;
  if (selected == IDLE) {
    if (secondsText && (!strcmp(name, "MOVE") || !strcmp(name, "SWEEP"))) {
      char *end = NULL;
      long pinDeg = strtol(secondsText, &end, 10);
      if (end == secondsText || *end || strtok_r(NULL, " \t", &cursor) ||
          pinDeg < -30 || pinDeg > 60 || pinDeg % 15 != 0) {
        Serial.println(F("#ERR,pin_deg_use_60_45_30_15_0_-15_-30"));
        return;
      }
      commandWithPin(name, (int16_t)pinDeg);
    } else if (!secondsText) command(name);
    else Serial.println(F("#ERR,unexpected_argument"));
    return;
  }
  if (phase != IDLE) { Serial.println(F("#ERR,busy")); return; }
  char *end = NULL;
  double seconds = secondsText ? strtod(secondsText, &end) : 0;
  if (!secondsText || end == secondsText || *end || strtok_r(NULL, " \t", &cursor) ||
      !isfinite(seconds) || seconds < 0.001 || seconds > 2147483) {
    Serial.println(F("#ERR,invalid_seconds")); return;
  }
  haveLog = false;
  phase = selected;
  sensorDurationMs = (uint32_t)(seconds * 1000.0 + 0.5);
  printSettings(phase == IMU_LOG ? F("IMU") : (phase == ENCODER_LOG ? F("ENCODER") : F("HC")), sensorDurationMs);
  printHeader(phase == IMU_LOG, phase == ENCODER_LOG, phase == HC_LOG);
  logStartMs = millis();
  lastSampleMs = logStartMs - (phase == HC_LOG ? SAMPLE_MS * SONAR_EVERY_N_FRAMES : SAMPLE_MS);
}

void pollCommands() {
  while (Serial.available()) {
    char ch = (char)Serial.read();
    if (ch == '\r' || ch == '\n') {
      if (overflowed) Serial.println(F("#ERR,command_length"));
      else if (used) { input[used] = 0; handleLine(input); }
      used = 0; overflowed = false;
    } else {
      if (used < sizeof(input)-1) input[used++] = (char)toupper((unsigned char)ch);
      else overflowed = true;
    }
  }
}

void setup() {
  Serial.begin(115200); controller.begin(38400); controller.listen();
  pinMode(TRIG, OUTPUT); pinMode(ECHO, INPUT); digitalWrite(TRIG, LOW);
  Wire.begin(); Wire.setClock(100000UL);
#if defined(WIRE_HAS_TIMEOUT)
  Wire.setWireTimeout(5000, true);
#endif
  stopMotor(); imuAddr = setupImu();
}

void loop() {
  pollCommands();
  uint32_t now = millis();
  if (singleSensorActive()) { sampleSingleSensor(now); return; }
  if (phase == IDLE || now - lastSampleMs < SAMPLE_MS) return;
  lastSampleMs = now;
  int32_t count = 0;
  bool valid = readEncoder(count);
  if (!valid && phase != STATIC_LOG) { fault(F("encoder_lost")); return; }
  if (phase == TO_START) {
    if (checkLeg(count)) { phase = AT_START; beginLog(count, true); }
    return;
  }
  uint32_t elapsed = now - logStartMs;
  logRow(elapsed, count, valid);
  if (phase == STATIC_LOG) {
    if (elapsed >= STATIC_MS) finish(F("ok"));
  } else if (phase == AT_START) {
    if (fabs(degreesAt(count) - START_DEG) > ARRIVE_TOL_DEG) { fault(F("start_moved")); return; }
    if (elapsed >= REST_MS) {
      int32_t issued = (int32_t)((millis() - logStartMs) * 1000UL);
      if (startLeg(END_DEG, count)) { cmdUs = issued; phase = SCANNING; }
    }
  } else if (phase == SCANNING) {
    if (reachedUs < 0 && fabs(degreesAt(count)-END_DEG) <= ARRIVE_TOL_DEG) reachedUs = (int32_t)(elapsed * 1000UL);
    if (checkLeg(count)) {
      if (!stopMotor()) { fault(F("stop_unconfirmed")); return; }
      stopUs = (int32_t)((millis()-logStartMs)*1000UL);
      tailStartMs = millis(); phase = AT_END;
    }
  } else if (phase == AT_END && millis() - tailStartMs >= TAIL_MS) {
    finish(F("ok"));
  }
}
