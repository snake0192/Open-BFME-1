# BFME Modern Android 1.0 – Installations-, Import- & Testanleitung

**Zielgeräte:** Retroid Pocket 6, Samsung Galaxy Fold 8, Android-ARM64-Geräte (Android 8.0+ / API 26+)  
**Zielarchitektur:** `arm64-v8a`  
**Ausgabedatei:** `BFME-Modern-Android-1.0-arm64.apk`

---

## 1. Installation der APK

1. Übertrage `BFME-Modern-Android-1.0-arm64.apk` auf dein Android-Gerät (USB-C oder Download).
2. Prüfe optional die SHA-256-Prüfsumme aus `BFME-Modern-Android-1.0-arm64.apk.sha256`.
3. Erlaube in den Android-Einstellungen die Installation aus unbekannten Quellen für deinen Dateimanager.
4. Tippe auf `BFME-Modern-Android-1.0-arm64.apk` und installiere die App.

**Signierungs- & Update-Strategie:**  
Entwicklungs- und Testbuilds sind mit einem reproduzierbaren Debug-Signaturschlüssel signiert. Für spätere produktive Releases sollte ein dedizierter lokaler Release-Keystore (niemals im Git-Repository eingecheckt) verwendet werden, sodass Updates nahtlos über bestehende Installationen gespielt werden können.

---

## 2. Import der rechtmäßig erworbenen Original-Spieldaten (Deutsch, PC 1.03)

Die App enthält **keine** geschützten Originaldateien.

1. Öffne **BFME Modern Android 1.0** und wechsle zum Tab **Daten**.
2. Wähle **Spielordner importieren (SAF)** oder **ZIP-Archiv importieren (SAF)**.
3. Wähle den Ordner deiner rechtmäßig erworbenen deutschen PC-Installation von *Der Herr der Ringe: Die Schlacht um Mittelerde 1* (Patch 1.03).
4. Benötigte Pflichtdateien:
   - `lotrbfme.exe`
   - `INI.big`
   - `Textures.big`
   - `Audio.big`
   - `German.big`
5. Tippe auf **Installation prüfen**: Die App verifiziert SHA-256-Prüfsummen sowie alle `BIGF`/`BIG4`-Archivheader.

---

## 3. Steuerung

### Controller-Modus (Retroid Pocket 6 & Bluetooth/USB-Controller)
- **Linker Analogstick:** Virtueller RTS-Mauszeiger (mit Deadzone-Filter & quadratischer Beschleunigung)
- **Rechter Analogstick:** Kamerabewegung (Pan)
- **LT / RT:** Kamerazoom (Heraus / Hinein)
- **A:** Einheiten-Auswahl / Halten für Auswahlrahmen
- **B:** Bewegungs- & Angriffsbefehl
- **D-Pad:** Einheiten-Gruppen & Menünavigation

### Touchscreen-Modus (Samsung Galaxy Fold 8 & Tablets)
- **Tippen:** Einheiten-Auswahl / Kontextbefehl
- **1-Finger-Ziehen (> 18 px):** Auswahlrahmen (Box-Select)
- **2-Finger-Ziehen / Pinch:** Kamerabewegung & Pinch-to-Zoom (konfliktfrei getrennt vom Auswahlrahmen)

### Maus & Tastatur
- Externe USB-/Bluetooth-Maus und Tastatur werden automatisch erkannt.

---

## 4. Empfohlene Grafikeinstellungen

- **Retroid Pocket 6 (1080p / Handheld):** Profil **Ausgewogen** oder **Hoch**, `1920x1080`, `30 FPS` (stabil/akkuschonend) oder `60 FPS` (Leistung).
- **Samsung Galaxy Fold 8 (Innen-Display):** Profil **Hoch** oder **Ultra**, `2160x1856`, `Hor+` aktiv, `Anisotrope Filterung 8x–16x`.
- **RayNeo AR-Brille / Externes Display:** `1920x1080`, Querformat, Controller-Modus.

---

## 5. Gebündelte Testanleitung (Retroid Pocket 6 & Galaxy Fold 8)

1. **Start & Hardware-Diagnose:** App öffnen -> Prüfen, ob oben NDK-Version (`arm64-v8a`), GPU-Renderer (Adreno/Xclipse) und Display-Anzahl korrekt angezeigt werden.
2. **Originaldaten-Import:** Tab **Daten** -> Ordner oder ZIP importieren -> **Installation prüfen** -> Verifizieren, dass alle BIG-Archive als gültig gemeldet werden.
3. **Einstellungen & Options.ini:** Tab **Grafik** (Profil wechseln), Tab **Anzeige** (Auflösung wählen), Tab **Performance** (`30 FPS` / `60 FPS`) -> Prüfen, dass `Options.ini` im isolierten Profil aktualisiert wird.
4. **Surface & Eingabetest:** Tab **Start** -> **Spiel starten** ->
   - Auf **Retroid Pocket 6:** Linker Stick bewegt virtuellen Cursor, rechter Stick meldet Kamera-Pan.
   - Auf **Galaxy Fold 8:** 1-Finger-Ziehen zeichnet grünen Auswahlrahmen; 2-Finger-Geste bricht Auswahlrahmen sauber ab und wechselt in Kamera-Pan.
5. **Lebenszyklus:** App in den Hintergrund wechseln und zurückkehren -> kein Absturz, sauberer Resume.

---

## 6. Bekannte Einschränkungen & Offener Blocker für vollständiges 1.0-Gameplay

- **Open-BFME-1 C++-Engine-Status:** Im Referenzcommit `b762573a` sind ~35,3 % des Codes verlinkt (87.443 offene Symbole, 371 x86-ASM-Dumps). Eine rein native ARM64-Kompilierung der Spielengine ist daher aktuell noch nicht möglich.
- **Kompatibilitäts-Laufzeitpaket:** Für die tatsächliche Ausführung der importierten x86-`lotrbfme.exe` im hybriden Ansatz wird ein separat paketiertes ARM64-Laufzeitpaket (Box64 + Wine WoW64 + DXVK/WineD3D) in `files/compat_runtime/` benötigt. Dieses Laufzeitpaket sowie ein praktischer Gameplay-Test mit urheberrechtlich geschützten Originaldateien sind in dieser CI-Umgebung nicht enthalten.
