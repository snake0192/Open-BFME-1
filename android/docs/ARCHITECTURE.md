# Android-Runtime-Audit

Stand der Ausgangsprüfung [4425054](https://github.com/snake0192/Open-BFME-1/commit/442505426bcecf250fe7a9adebc9b172cf13df88). Der frühere Workflow prüfte native und JVM-Tests sowie Bibliotheksnamen. Box64 wurde mit BOX32=OFF gebaut. Der Launcher setzte DISPLAY und PULSE_SERVER ohne Server, schrieb Eingaben ohne Empfänger, beendete leere Queues und verband die Surface mit keinem Renderer. Er übersprang wineboot und installierte x86-D3D9 in beiden Verzeichnissen. SHA-256 wurde nur ausgegeben. Der ZIP-Import entfernte Unterordner. Die EXE allein belegt keine vollständige Installation.

## Aktueller Aufbau

Der Android-Testbuild installiert nach Bestätigung eine separate, auf Größe und SHA-256 festgelegte [Winlator-11.3-APK](https://github.com/brunodev85/winlator/releases/tag/v11.3.0). Kein ausführbarer ARM-Code aus einem beschreibbaren App-Ordner der BFME-App. Die Runtime besitzt eine eigene Android-UID. Kein Root oder Abschalten von SELinux vorgesehen. Die Freigabe über einen lokalen Download-Unterordner ist ein bewusster Datenaustausch außerhalb der privaten App-Verzeichnisse. Auf neueren Geräten können Herstellerregeln, 16-KiB-Seiten, Treiber und Einschränkungen älterer Target-SDKs die Runtime blockieren.

Der [geprüfte Winlator-Quellstand](https://github.com/brunodev85/winlator-app/tree/d8a1a25084afa1530e76cf2739b8aa730624b7f3/app/src/main) exportiert MainActivity. Die Extras container_id und start_path führen zum ContainerFileManagerFragment. Erst die Dateiauswahl öffnet die private XServerDisplayActivity mit exec_path. Diese Schnittstelle ist versionsabhängig. XServerView, GLRenderer, Touch-/Controllerverarbeitung, ALSA- oder PulseAudio-Komponenten, RootFS und Prefix liegen in Winlator. Die alte private Socket-Brücke ist entfernt. Ein Gerätetest muss diese Kette noch bestätigen.

## Komponenten und Herkunft

* [Winlator](https://github.com/brunodev85/winlator) 11.3, Hauptprojekt LGPL-2.1, mit eigenen Lizenzen der mitgelieferten Komponenten. Die APK kommt unverändert vom Anbieter. Die BFME-APK enthält keinen Winlator-Code.
* [Box64](https://github.com/ptitSeb/box64) 0.4.4, MIT. [Wine](https://gitlab.winehq.org/wine/wine) 10.10 Custom laut WineInfo, LGPL-2.1-or-later, mit WineD3D. Im RootFS geprüft wurden bin/wine, wineserver, i386- und x86_64-ntdll, wow64.dll, winepulse.so, winealsa.so, libX11 und libvulkan. Keine vollständige Lizenzprüfung aller Abhängigkeiten oder proprietären Treiber.
* [DXVK](https://github.com/doitsujin/dxvk) 2.4.1 und 1.10.3, zlib. Im 2.4.1-Archiv per PE-Header bestätigt wurden system32/d3d9.dll als AMD64 PE32+ und syswow64/d3d9.dll als i386 PE32. Die Installation übernimmt der Container.
* Eigene Win32-Quellen in android/probes, MIT. Die Windows-Testprogramme enthalten keine BFME-Daten.

## Nachweise und Grenzen

[Erster Host-Test](https://github.com/snake0192/Open-BFME-1/actions/runs/50623152602) unter Linux mit Wine32, Xvfb und Software-GL. 452 Frames, Klick empfangen, RGB (36,96,219) und (32,189,96). Ohne Audioausgang meldete waveOut Status 2. Der erweiterte Job prüft zusätzlich einen virtuellen Ausgang. Der lokale x86-64-Lauf unter Kron4ek Wine 12.0-rc2 mit WineD3D lieferte 452 Frames, Klick, waveOut 0 und PCM-Spitzenwert 6984 am PulseAudio-Monitor. Lokales WoW64 scheiterte beim Laden der 32-Bit-ntdll. Der 64-Bit-Starthelfer wurde mit der freien Probe als Kindprozess in einem Pfad mit Leerzeichen geprüft. Keine dieser Messungen belegt Android, DXVK auf einem Gerät oder BFME-Gameplay.
