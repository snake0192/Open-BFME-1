# BFME Modern – Codex-Integration

Die native Basis ist das nachgewiesen unter Windows gespielte 0.24-dev.
Die vier auswählbaren Binärvarianten liegen als BFMD1-Deltas im selben
Paket. Das Profil und die Save-Verzeichnisse folgen weiterhin dem
deutschen Codex-Launcher. Die Options.ini wird gesichert und nach dem
Spiel zurückgeschrieben. Die neue Spielkopie liegt unter
%LOCALAPPDATA%\Open-BFME-Modern\Launcher-Codex-Integration.

## Installation und ein gebündelter Windows-Test

1. Paket entpacken und Play-Modern010.vbs öffnen. Als Quelle die
   vollständige Kopie 0.9-Graphics-C-ecd49029 oder eine der beiden anderen
   bekannten 0.9-Kopien auswählen. Das Paket erwartet apt/options.big
   aus dieser Kopie. Bestehende Ordner bleiben unverändert.
2. Mit ausgeschalteten Erweiterungen einmal starten. Hauptmenü,
   deutschen Spielstand, Kamerascroll, Alt+Tab und normales Beenden prüfen.
3. Erweiterungen einschalten. Für das vollständige Profil unter Grafik
   Custom wählen, AF auf 8 oder 16 setzen und Rahmenlos oder VSync wählen.
   Start und dieselbe Szene wiederholen. Auf Filterung, Darstellung und
   Auswahl am Bildrand achten. Die Zeitsteuerung bleibt Original.
4. Bei einem Fehler den Startbericht aus Diagnoseberichte aufbewahren.
   AF auf 0 stellen, um nur Anzeige zu starten, oder VSync auf Standard
   und Vollbild beziehungsweise Fenster wählen, um nur Grafik zu
   starten. Erweiterungen ausschalten installiert wieder die native
   Standardvariante. Für diesen Wechsel ist keine zweite Spielkopie nötig.

Das Grafikprofil wählt native Einzelwerte für Textur, Partikel, 3D- und
2D-Schatten, Terrain-Beleuchtung, glatte Wasserkanten, Hitzeffekte und
dynamisches LOD. Hor+ ist Bestandteil von 0.24-dev. Scrolltempo wird
über die originale ScrollFactor-Option gesetzt. Die optionalen
Anzeigepatches ändern die Fenstergeometrie außerhalb von Device Reset
und schreiben am Pre-Reset-Punkt nur das Präsentationsintervall.

Das Paket setzt keine neue native Profilumleitung und keinen Zeitgeber
ein. Erweiterte Kamera-Eingriffe, Bloom, größere Schattenpuffer und
Wasser-Sampler-Hooks sind für die Erstabnahme zurückgestellt.
