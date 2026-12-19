# BFME Modern 0.30-Codex unter Windows

Entpacke das ZIP und starte `Play-Modern010.vbs`. Wähle eine vollständige
BFME-1.03-Installation mit den unveränderten Dateien aus der unterstützten
Workshop-Basis. Der Launcher prüft EXE und `apt/options.big` gegen
`Payload.json`. Andere EXE- oder Options-BIG-Versionen werden abgelehnt.
Das Paket liefert Differenzdaten und rekonstruiert die beiden Dateien
lokal. Python ist nur für die optionale Diagnoseauswertung erforderlich.

Die Spielkopie und Launcher-Einstellungen liegen unter
`%LOCALAPPDATA%\Open-BFME-Modern\Launcher-0.30-Codex`. BFME verwendet
`%APPDATA%\BFME-Codex` für Spieloptionen und Spielstände. Unter
**Profil importieren** lässt sich ein vorhandener BFME-Profilordner
auswählen. Fehlende Options- und Save-Dateien werden kopiert.
Vorhandene Codex-Dateien und die Originaldateien bleiben erhalten.

## Einstellungen und Vergleichstest

1. **Custom** auswählen. **Texturfilter** aktiviert die native anisotrope
   Filterung, **3D-Schatten** die Schattenvolumen, **Terrainlicht** die
   nativen Light- und Cloudmaps und **Weiche Ufer** den sanften
   Wasserübergang. Custom fordert volle Texturauflösung an. Als
   Vergleich die verfügbaren Optionen einzeln aus- und einschalten.
2. **Scrolltempo** wählen. Ruhig, Normal und Schnell schreiben die
   nativen Werte 25, 50 und 75. In Moria oder einem Gefecht dieselbe
   Strecke scrollen und Mausauswahl sowie Zoom kurz prüfen.
3. Bei passendem Bildschirm 2560×1080 oder 3440×1440 auswählen.
   HUD und Mausprojektion prüfen. Für den Vergleich mit früheren
   Versionen ist 1920×1080 zweckmäßig.
4. Eine größere Gefechtsschlacht mit Schatten und Terrainlicht ansehen.
   In Moria Gandalf und Aragorn im selben Spielstand beobachten.
   Speichern, laden, Alt+Tab und reguläres Beenden prüfen.

Die Engine nutzt ihren Originaltakt. G-01, G-02 und G-03 sind weiterhin
offen. Der Launcher installiert keine Fremd-DLLs und aktiviert weder
DXVK noch LAA. Updates benötigen einen vertrauenswürdigen entpackten
Codex-Paketordner mit derselben unterstützten Originalbasis.
