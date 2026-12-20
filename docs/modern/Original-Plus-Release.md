# Original Plus – Freigabe und Inventar

Unified bleibt am bestätigten Referenzpunkt b762573ac0723bf85460d847428559543e951391 (CI 50531537403). Die Bestätigung gilt dem Launcher. Keine Übertragung auf die Abnahme einer Neuinstallation. Nur alex/original-plus dient der Windows-Auslieferung. Anleitung und Kompatibilität in Original-Plus.md. Die Spielkopie und der ANSI-/Unicode-Profilname sind isoliert. Die Profileinträge in der Engine haben dieselbe Bytezahl wie zuvor.

## Freigabesperre

Der letzte CI-Schritt für einen ausdrücklich angeforderten Entwurf verwendet ausschließlich die unveröffentlichte Draft-Funktion und das geprüfte Artefakt aus demselben Lauf. Keine Veröffentlichung, kein manuelles Anlegen eines Tags, kein Ersetzen eines vorhandenen Entwurfs. Original Plus erst nach erfolgreicher lokaler Neuinstallation, expliziter Freigabe von Alex und Kontrolle auch der automatisch angebotenen Quellarchive veröffentlichen. Vorgesehener Tag `original-plus-v1.0`. Bei fehlender Draft-Berechtigung den ZIP-Download mit dem Actions-Digest vergleichen und offline behalten. Das entpackte Paket benötigt keine Verbindung zu GitHub.

## Bereinigungsvorschlag ohne Löschauftrag

* Lauf 50470592198, Artefakte 17303420802 (combined), 17303366177 (Hor+) und 17302933373 (ohne Hor+) haben gemäß Workflow 650e7f79 vollständige lotrbfme.exe und apt/options.big als Inhalt. Zugriff durch Inhaber prüfen und separat zur Entfernung vormerken. Nur Prüfsummen, Commit und Testergebnisse archivieren. Vergleichbare Uploads aus 50462729863 und 50404268419 auf denselben Inhalt prüfen. Keine alten ZIPs neu verteilen.
* Auch bereits versionierte inputs und mods/dist enthalten Originaldaten. export-ignore schützt lokale git archive-Exporte, ändert aber keine historischen Commits und beseitigt keine direkten Repo-Zugriffe. Repository-Zugriff und Vertriebsrechte separat klären. Keine Veröffentlichung über automatische Quellarchive ohne Inhaltskontrolle.
* Vergleichsstände alex/modernization-{codex,gemini,unified,codex-integration}, alex/limiter-bridge, alex/offline-fps-research, alex/player-camera-research und alex/widescreen-prototype samt Commit-IDs, Forschungsberichten und Beweisdaten archivieren. Keine Branch- oder Historienänderung. Android separat belassen.
* Historische FPS-, Profiler- und Render-Workflows nur für Forschung nutzen. Im Release nur bfme-staged-verification.yml ausführen. D3D9-Probe und Renderprotokolle bleiben interne CI-Nachweise, keine Release-Downloads. Alte build/-Ausgaben und temporäre Patch-Ordner erst nach Prüfung separater Sicherungen verwerfen. targets/game/reverse/symbols.csv.bak vor einem etwaigen Aufräumen mit dem Ledger vergleichen.
* Lokal nur erkannte alte Diagnose-JSONs nach Vorschau und geprüfter Sicherung einzeln entfernen. Die Aktion verschiebt Daten und schafft keinen garantierten freien Platz. Keine pauschale Freigabe für alte Launcher, Rückfälle, lokale Quellkopien, Profile, Karten oder Archive.
