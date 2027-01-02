// airvalve_esp32: garage compressed-air valve timer (Rob Bedichek, started 2026-12-05).
//
// Board: Waveshare ESP32-S3-Relay-1CH (ESP32-S3R8, 2.4 GHz Wi-Fi, one 10 A relay), the same board as recirc.
// The valve is a U.S. Solid 2-wire auto-return motorized ball valve, 12 VDC: open while powered, closes when
// power is removed.  It gates air from the CAT-20040DCAD compressor into the garage distribution line.
// The valve's + wire is on +12 V; the onboard relay switches its - wire to the 12 V return (COM on the return,
// NO to the valve's - wire).
//
// What it does:
//   A press of the lighted button opens the valve; another press closes it.  An open valve closes by itself
//   after auto_off_min minutes (60 by default).  It always starts closed (after a reboot or a power failure).
//   The button's bi-colour LED ring is set by the relay contact, not by a GPIO: green while the valve is powered,
//   red while the relay is at rest (a 2N3904 on the NO node drives the red), dark with no 12 V.
//
// Hardware:
//   IO47  relay (high = closed = valve powered = air on)
//   IO2   button to board GND (via ~60 ft of Cat5): 2.2k pull-up to 3V3, 68 nF to GND and a 220 ohm series
//         resistor at the board; a press reads about 0.3 V
//
// Network: Wi-Fi, one or two networks compiled in by avctl; with two it scans and joins whichever it sees,
// and scans again after 3 minutes without a connection.
//   http://airvalve/status   JSON state          http://airvalve/log   recent output
//   POST /cmd    (X-Token) a console command    POST /update (X-Token) load firmware from the LAN
//
// Console commands (USB serial, or POST /cmd):
//   on [minutes] | off               open the valve (for auto_off_min, or the given minutes) | close it
//   set autooff <minutes>            default run time (1-720); "set" alone lists it
//   reboot | help

#include <Arduino.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <WebServer.h>
#include <Update.h>
#include <Preferences.h>
#include <esp_task_wdt.h>
#include <time.h>

#include "secrets.h"   // AV_WIFI_SSID, AV_WIFI_PASS (optional AV_WIFI2_SSID, AV_WIFI2_PASS), AV_LAN_TOKEN: written by avctl, not in git
#include "version.h"   // AV_BUILD_ID: written by avctl on every build, not in git

#define HOSTNAME        "airvalve"
#define RELAY_PIN       (47)
#define BUTTON_PIN      (2)
#define SERIAL_BAUD     (115200)
#define TIMEZONE        "PST8PDT,M3.2.0,M11.1.0"
#define LOG_BYTES       (16 * 1024)

Preferences prefs;
WebServer server(80);

int auto_off_min = 60;
bool valve_open = false;
unsigned long open_ms;            // millis() when the valve opened
unsigned long run_ms;             // how long this opening lasts
unsigned long opens;              // since boot
char reset_cause = 'X';

// ---------------------------------------------------------------------------------------------------------------
// Log: timestamped lines to serial and to a ring kept for /log

String recent;

String timestamp(void)
{
  time_t t = time(nullptr);
  if (t < 1700000000) return "+" + String(millis() / 1000) + "s";
  struct tm tm;
  localtime_r(&t, &tm);
  char buf[24];
  strftime(buf, sizeof(buf), "%Y-%m-%d %H:%M:%S", &tm);
  return buf;
}

void log_event(const String &what)
{
  String line = timestamp() + " " + what + "\n";
  Serial.print(line);
  recent += line;
  if (recent.length() > LOG_BYTES) {
    int cut = recent.indexOf('\n', recent.length() - LOG_BYTES * 3 / 4);
    recent = recent.substring(cut + 1);
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Valve

void relay(bool on) { digitalWrite(RELAY_PIN, on ? HIGH : LOW); }

void open_valve(int minutes, const char *why)
{
  run_ms = (unsigned long)minutes * 60000UL;
  open_ms = millis();
  if (!valve_open) opens++;
  valve_open = true;
  relay(true);
  log_event("open (" + String(why) + ") for " + String(minutes) + " min");
}

void close_valve(const char *why)
{
  if (!valve_open) return;
  valve_open = false;
  relay(false);
  log_event("close (" + String(why) + ") after " + String((millis() - open_ms) / 60000UL) + " min");
}

void watch_timer(void)
{
  if (valve_open && millis() - open_ms >= run_ms) close_valve("timer");
}

void watch_button(void)           // Called every 50 ms; a press held 0.15 s or more toggles the valve
{
  static int low_count;
  if (digitalRead(BUTTON_PIN) == LOW) {
    if (++low_count == 3) {
      if (valve_open) close_valve("button");
      else open_valve(auto_off_min, "button");
    }
  } else {
    low_count = 0;
  }
}

long minutes_left(void) { return valve_open ? (long)((run_ms - (millis() - open_ms)) / 60000UL) : 0; }

// ---------------------------------------------------------------------------------------------------------------
// Commands

void load_settings(void)
{
  prefs.begin("airvalve", true);
  auto_off_min = prefs.getInt("autooff", 60);
  prefs.end();
}

String run_command(String line)
{
  line.trim();
  int sp = line.indexOf(' ');
  String verb = sp < 0 ? line : line.substring(0, sp);
  String rest = sp < 0 ? "" : line.substring(sp + 1);
  rest.trim();
  if (verb == "on") {
    int m = rest.length() ? rest.toInt() : auto_off_min;
    if (m < 1 || m > 720) return "minutes must be 1-720";
    open_valve(m, "command");
    return "open for " + String(m) + " min";
  }
  if (verb == "off") { close_valve("command"); return "closed"; }
  if (verb == "set") {
    if (rest.length() == 0) return "autooff " + String(auto_off_min);
    if (rest.startsWith("autooff ")) {
      int m = rest.substring(8).toInt();
      if (m < 1 || m > 720) return "autooff must be 1-720 minutes";
      auto_off_min = m;
      prefs.begin("airvalve", false);
      prefs.putInt("autooff", m);
      prefs.end();
      log_event("autooff set to " + String(m) + " min");
      return "autooff " + String(m);
    }
    return "set autooff <minutes>";
  }
  if (verb == "reboot") { log_event("reboot by command"); delay(300); ESP.restart(); }
  return "commands: on [minutes] | off | set [autooff <minutes>] | reboot";
}

void watch_serial(void)
{
  static String buf;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r' || c == '\n') {
      if (buf.length()) Serial.println(run_command(buf));
      buf = "";
    } else if (buf.length() < 200) {
      buf += c;
    }
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Network

static bool authorized(void)
{
  if (server.header("X-Token") == AV_LAN_TOKEN) return true;
  server.send(403, "text/plain", "forbidden\n");
  return false;
}

void handle_status(void)
{
  String s = "{\n";
  s += "  \"build\": \"" AV_BUILD_ID "\",\n";
  s += "  \"time\": \"" + timestamp() + "\",\n";
  s += "  \"uptime_s\": " + String(millis() / 1000) + ",\n";
  s += "  \"reset_cause\": \"" + String(reset_cause) + "\",\n";
  s += "  \"valve_open\": " + String(valve_open ? "true" : "false") + ",\n";
  s += "  \"minutes_left\": " + String(minutes_left()) + ",\n";
  s += "  \"autooff_min\": " + String(auto_off_min) + ",\n";
  s += "  \"opens_since_boot\": " + String(opens) + ",\n";
  s += "  \"rssi\": " + String(WiFi.RSSI()) + "\n";
  s += "}\n";
  server.send(200, "application/json", s);
}

void handle_log(void) { server.send(200, "text/plain", recent); }

void handle_cmd(void)
{
  if (!authorized()) return;
  server.send(200, "text/plain", run_command(server.arg("plain")) + "\n");
}

bool update_authorized = false;

void handle_update_upload(void)
{
  HTTPUpload &upload = server.upload();
  esp_task_wdt_reset();           // The whole upload runs inside handleClient(); feed the watchdog per chunk
  if (upload.status == UPLOAD_FILE_START) {
    update_authorized = server.header("X-Token") == AV_LAN_TOKEN;
    if (update_authorized) { close_valve("update"); Update.begin(UPDATE_SIZE_UNKNOWN); }
  } else if (!update_authorized) {
    return;
  } else if (upload.status == UPLOAD_FILE_WRITE) {
    Update.write(upload.buf, upload.currentSize);
  } else if (upload.status == UPLOAD_FILE_END) {
    Update.end(true);
  } else if (upload.status == UPLOAD_FILE_ABORTED) {
    Update.abort();
  }
}

void handle_update_done(void)
{
  if (!update_authorized) { server.send(403, "text/plain", "forbidden\n"); return; }
  if (Update.hasError()) { server.send(500, "text/plain", String("update failed: ") + Update.errorString() + "\n"); return; }
  server.send(200, "text/plain", "ok, restarting\n");
  log_event("new firmware loaded from the LAN; restarting");
  delay(500);
  ESP.restart();
}

struct WifiNet { const char *ssid, *pass; };
const WifiNet WIFI_NETS[] = {
  {AV_WIFI_SSID, AV_WIFI_PASS},
#ifdef AV_WIFI2_SSID
  {AV_WIFI2_SSID, AV_WIFI2_PASS},
#endif
};
const int WIFI_NET_COUNT = sizeof(WIFI_NETS) / sizeof(WIFI_NETS[0]);

void wifi_join(void)
{
  const WifiNet *pick = &WIFI_NETS[0];
  if (WIFI_NET_COUNT > 1) {
    esp_task_wdt_reset();
    int n = WiFi.scanNetworks();           // blocking, about 2 s
    esp_task_wdt_reset();
    bool found = false;
    for (int k = 0; k < WIFI_NET_COUNT && !found; k++)
      for (int i = 0; i < n; i++)
        if (WiFi.SSID(i) == WIFI_NETS[k].ssid) { pick = &WIFI_NETS[k]; found = true; break; }
    WiFi.scanDelete();
  }
  Serial.printf("# joining Wi-Fi %s\n", pick->ssid);
  WiFi.begin(pick->ssid, pick->pass);
}

void watch_wifi(void)             // Called every second
{
  static unsigned long down_since;
  if (WiFi.status() == WL_CONNECTED) { down_since = 0; return; }
  unsigned long now = millis();
  if (down_since == 0) { down_since = now; return; }
  if (WIFI_NET_COUNT > 1 && now - down_since > 180000UL) {
    down_since = now;
    WiFi.disconnect();
    wifi_join();
  }
}

void setup_network(void)
{
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(HOSTNAME);
  WiFi.setSleep(false);
  WiFi.setAutoReconnect(true);
  WiFi.onEvent([](arduino_event_id_t e, arduino_event_info_t info) {
    if (e == ARDUINO_EVENT_WIFI_STA_GOT_IP) log_event("Wi-Fi up, " + WiFi.localIP().toString() + ", rssi " + String(WiFi.RSSI()));
    if (e == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) Serial.printf("# Wi-Fi lost (reason %d)\n", info.wifi_sta_disconnected.reason);
  });
  wifi_join();
  configTzTime(TIMEZONE, "pool.ntp.org", "time.nist.gov");
  const char *headers[] = {"X-Token"};
  server.collectHeaders(headers, 1);
  server.on("/", HTTP_GET, handle_status);
  server.on("/status", HTTP_GET, handle_status);
  server.on("/log", HTTP_GET, handle_log);
  server.on("/cmd", HTTP_POST, handle_cmd);
  server.on("/update", HTTP_POST, handle_update_done, handle_update_upload);
  server.begin();
  MDNS.begin(HOSTNAME);
  MDNS.addService("http", "tcp", 80);
}

void setup_reset_cause(void)
{
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON:  reset_cause = 'P'; break;
    case ESP_RST_BROWNOUT: reset_cause = 'B'; break;
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT:      reset_cause = 'W'; break;
    case ESP_RST_SW:       reset_cause = 'S'; break;
    case ESP_RST_PANIC:    reset_cause = 'C'; break;
    default:               reset_cause = 'X'; break;
  }
}

// ---------------------------------------------------------------------------------------------------------------

void setup(void)
{
  relay(false);                   // Closed before the pin is even an output, and on every boot
  pinMode(RELAY_PIN, OUTPUT);
  relay(false);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  Serial.begin(SERIAL_BAUD);
  recent.reserve(LOG_BYTES + 256);
  load_settings();
  setup_reset_cause();
  log_event("reboot airvalve " AV_BUILD_ID " reset cause " + String(reset_cause) + ", autooff " + String(auto_off_min) + " min");
  setup_network();
  esp_task_wdt_config_t wdt_config = {.timeout_ms = 8000, .idle_core_mask = 0, .trigger_panic = true};
  esp_task_wdt_reconfigure(&wdt_config);
  esp_task_wdt_add(nullptr);
}

void loop(void)
{
  static unsigned long last_50ms, last_1s;
  esp_task_wdt_reset();
  server.handleClient();
  unsigned long now = millis();
  if (now - last_50ms >= 50) {
    last_50ms = now;
    watch_button();
    watch_timer();
    watch_serial();
  }
  if (now - last_1s >= 1000) {
    last_1s = now;
    watch_wifi();
  }
  delay(2);
}
