# Flutter & Android MCP Server

MCP server s kompletním Flutter + Android SDK vývojovým prostředím.
Umožňuje buildovat APK, spouštět testy, analyzovat kód a instalovat appky na zařízení.

## Co server umí

| Tool | Popis |
|------|-------|
| `flutter_create` | Vytvoří nový Flutter projekt |
| `flutter_pub_get` | Stáhne závislosti |
| `flutter_analyze` | Statická analýza kódu |
| `flutter_test` | Spustí testy |
| `flutter_build_apk` | Builduje APK (debug/release/profile) |
| `flutter_build_aab` | Builduje App Bundle |
| `flutter_format` | Formátuje Dart kód |
| `flutter_doctor` | Zobrazí stav prostředí |
| `adb_devices` | Vypíše připojená zařízení |
| `adb_install` | Nainstaluje APK na zařízení |
| `adb_shell` | Spustí příkaz na zařízení |
| `adb_logcat` | Zobrazí logy ze zařízení |
| `write_dart_file` | Zapíše soubor do projektu |
| `read_file` | Přečte soubor z projektu |
| `sdkmanager_list` | Vypíše Android SDK balíčky |
| `sdkmanager_install` | Nainstaluje Android SDK balíček |

## Instalace (Ubuntu/Debian)

```bash
# 1. Java 21
sudo apt-get install -y openjdk-21-jdk

# 2. Flutter SDK
sudo curl -sL https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_3.32.1-stable.tar.xz | sudo tar xJ -C /opt
git config --global --add safe.directory /opt/flutter

# 3. Android SDK
sudo mkdir -p /opt/android-sdk/cmdline-tools
sudo curl -sL https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -o /tmp/cmdtools.zip
sudo unzip -q /tmp/cmdtools.zip -d /opt/android-sdk/cmdline-tools
sudo mv /opt/android-sdk/cmdline-tools/cmdline-tools /opt/android-sdk/cmdline-tools/latest

export ANDROID_HOME=/opt/android-sdk
export PATH=$PATH:/opt/flutter/bin:/opt/android-sdk/cmdline-tools/latest/bin:/opt/android-sdk/platform-tools

yes | sdkmanager --licenses
sdkmanager "platform-tools" "platforms;android-34" "build-tools;34.0.0"
flutter config --android-sdk /opt/android-sdk --no-analytics

# 4. Python závislosti
pip install mcp

# 5. cloudflared (pro veřejnou URL)
sudo curl -sL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o /usr/local/bin/cloudflared
sudo chmod +x /usr/local/bin/cloudflared
```

## Spuštění

```bash
# Spustí MCP server + Cloudflare Tunnel a vypíše veřejnou URL
bash start_mcp_tunnel.sh
```

Výstup bude obsahovat URL ve tvaru:
```
╔══════════════════════════════════════════════════════════════╗
║  MCP Server je dostupný na:                                 ║
║  https://abc-def-xyz.trycloudflare.com/mcp
╚══════════════════════════════════════════════════════════════╝
```

## Konfigurace Claude Desktop

Do `claude_desktop_config.json` přidej:

```json
{
  "mcpServers": {
    "flutter-android": {
      "type": "http",
      "url": "https://abc-def-xyz.trycloudflare.com/mcp"
    }
  }
}
```

Cesta ke konfiguračnímu souboru:
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

## Připojení fyzického zařízení

Pro instalaci APK přímo na telefon:
1. Na telefonu: **Nastavení → Vývojářské možnosti → Ladění přes USB** zapnout
2. Připoj telefon USB kabelem k počítači kde server běží
3. V Claude použij tool `adb_devices` pro ověření připojení
4. Pak `adb_install` pro instalaci APK

## Poznámky

- Projekty se ukládají do `/tmp/flutter_projects/` (dočasné!)
- Pro trvalé projekty uprav `WORK_DIR` v `flutter_android_mcp_server.py`
- Server poslouchá na portu **8765**
- MCP endpoint: `http://localhost:8765/mcp`
