# 069-unified-profile — Isolated ANSI/Unicode User Profile (BFME-Modern-031)

Adopted from 0.30-Codex (`065-codex-profile`) and mapped to the dedicated
`BFME-Modern-031` leaf.

Redirects the two verified `%APPDATA%` leaf concatenations inside
`GlobalData::parseGameDataDefinition` (`game/GameEngine/Source/Common/GlobalDataParseDefinition.cpp`):

- ANSI site `0x00085D86` (`8bd08a0840`) -> `"BFME-Modern-031\0"`
- Unicode (UTF-16LE) site `0x00085E68` (`508d942438010000`) -> `L"BFME-Modern-031\0"`

Because the leaf is short (15 ASCII characters, well below German retail's
40-character leaf), both `MAX_PATH` buffers remain safe on ANSI and Unicode
Windows locales. Leaves the Windows Registry, retail user data, 0.30-Codex
(`BFME-Codex`), and 0.30-Gemini installations completely untouched.
