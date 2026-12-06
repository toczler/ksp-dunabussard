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

Schritt 2, die **Rakete** (`craft/Dunabussard.craft`): einfacher Lander als Sonde auf der Munfalke-Trägerrakete. Der Lander sitzt unter einer Nutzlastverkleidung, die oberhalb der Atmosphäre abgeworfen wird. Die Transferstufe übernimmt Ausschuss, Kurskorrekturen und Einbremsen (2.523 m/s, nötig 1.807), der Lander nur die Landung mit drei Fallschirmen (1.733 m/s, nötig ~300). Im Spiel geprüft.

Geplant: Autopilot für Start, Ausschuss, Kurskorrektur, Einbremsen, dann Landung.

Inoffizielles Fanprojekt. Von **Toczler**, mit KI-Unterstützung (Claude). Lizenz: [MIT](LICENSE).
