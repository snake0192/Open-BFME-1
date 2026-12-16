# Gezielter Grafikvergleich unter Windows

Der allgemeine Spieltest ist abgeschlossen. Für den Grafikvergleich genügt
eine kurze Szene unmittelbar vor der Gebäudefertigstellung. Bitte offline
arbeiten und die Originalinstallation unverändert lassen.

## Zwei Fassungen aus demselben Build

[GitHub-Lauf 49852215093](https://github.com/snake0192/Open-BFME-1/actions/runs/49852215093)
hat beide Fassungen aus Commit `7d864ec3efe006d6ed876157ceef6f41bc0b83c6` erzeugt.
Die vorhandene Testkopie B kann bei passender EXE und Optionsdatei bleiben.

| Fassung | SHA-256 der lotrbfme.exe |
| --- | --- |
| [A · Hor+ ohne 060–062](https://github.com/snake0192/Open-BFME-1/actions/runs/49852215093/artifacts/17024458911) | `63802916ef40530ce79fa6450491a0063d933c2d30afac9385d62e68dc81c803` |
| [B · getestete 0.9-dev mit inaktiven Änderungen](https://github.com/snake0192/Open-BFME-1/actions/runs/49852215093/artifacts/17026211735) | `d5960dc0166f04d6e296056c5f3e44cdb57cdb479d640fd51ba27b7d626dd8bf` |

Für beide gilt bei `apt\options.big` der SHA-256-Wert
`f4188c7361ca63ad9e4c1e284266fbd3a2f81e5422ab6380e2be2326c8a8a1b5`.
Im jeweiligen Ordner mit PowerShell prüfen.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\lotrbfme.exe, .\apt\options.big
```

Bei Abweichungen abbrechen. Vor dem Test Spiel beenden, Profil und
Spielstände sichern. Für A eine getrennte vollständige Kopie des
funktionierenden Testordners verwenden. Nur die beiden geprüften
Dateien in dieser Kopie austauschen. Die EXE direkt aus dem jeweiligen
Ordner starten. Nach dem Test die bisherige Fassung weiterverwenden und
bei Bedarf die gesicherten Einstellungen wiederherstellen.

## Ein Vergleich

1. Einen neuen Spielstand kurz vor Fertigstellung anlegen. Karte, Fraktion,
   Gebäude, Auflösung und Windows-Anzeigeskalierung notieren.
2. In B und A denselben Stand bei gleicher Kameraposition, Zoomstufe und
   Auflösung laden. Je einen kurzen Clip mit dem ganzen Bildschirm von
   etwa zwei Sekunden vor bis vier Sekunden nach Fertigstellung aufnehmen.
   Falls möglich, die Kamera direkt danach leicht verschieben.
3. Je Fassung festhalten, ob der Strich sichtbar ist und ob er an der
   Minikarte, am Bildschirmrand, am Gebäude oder im Gelände erscheint.
   Bewegt er sich mit der Welt oder bleibt er an einer Bildschirmposition?
4. Für die GUI genügt ein unbeschnittener Screenshot der betroffenen Ansicht
   in B. Bitte markieren, was gestreckt, versetzt oder abgeschnitten ist
   und ob Mauszeiger und Klickfläche übereinstimmen. Ein 4:3-Vergleich
   derselben Ansicht ist hilfreich, sofern ohne Aufwand möglich.

Bei einem Unterschied nur die abweichende Szene nochmals prüfen. Beide
Fassungen verwenden Hor+ und dieselbe Optionsdatei. Ein gemeinsamer Fehler
lässt sich mit diesem Paar allein keinem dieser Bestandteile zuordnen.
