# Dunabussard – unbemannte Mission zur Duna (Kerbal Space Program)

*English: [README.md](README.md)*

Nachfolger von [Munfalke 1](https://github.com/toczler/ksp-munfalke). **Dunabussard** ist
eine Sonde für Duna, den ersten Planeten: eigene Rakete und kRPC-Autopilot, Schritt für Schritt.

Stand: Schritt 1, der **Transferplaner**. Er berechnet die nächsten Startfenster
(Kerbin → Duna etwa alle 910 Tage) und das Delta-v jedes Manövers:

```sh
python dunabussard/plan_transfer.py --budget       # liest das laufende Spiel (nur lesend)
python dunabussard/plan_transfer.py --offline      # Standardwerte, ohne Spiel
```

Schritt 2, die **Rakete** (`craft/Dunabussard.craft`): einfacher Lander als Sonde auf der Munfalke-Trägerrakete. Der Lander sitzt unter einer Nutzlastverkleidung, die oberhalb der Atmosphäre abgeworfen wird. Die Transferstufe übernimmt Ausschuss, Kurskorrekturen und Einbremsen (2.626 m/s, nötig 1.807), der Lander nur die Landung mit Triebwerk und einem Fallschirm (1.936 m/s, nötig ~300). Im Spiel geprüft.

Schritt 3 und 4, der **Autopilot** (`dunabussard/autopilot.py`): fliegt alles selbst – Warten auf das Startfenster, Aufstieg, Ausschuss, Kurskorrekturen (an Mun, Minmus und Ike vorbei), Einbremsen, Deorbit und Landung. Drei Landungen auf Duna im Spiel. Details auf Englisch in [README.md](README.md).

```sh
python dunabussard/autopilot.py --execute --goal land
```

Inoffizielles Fanprojekt. Von **Toczler**, mit KI-Unterstützung (Claude). Lizenz: [MIT](LICENSE).
