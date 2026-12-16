# Decky KDE Connect Plugin

Runs KDE Connect in Game Mode, so a phone can act as touchpad, keyboard and remote.

1. Install the plugin and turn on **Enable**.
2. Open KDE Connect on the phone, on the same network, and pair from the plugin's panel.

This is a port of [safijari/Decky-KDE-Connect](https://github.com/safijari/Decky-KDE-Connect) that does not assume
a Steam Deck: no fixed user name, home folder or display numbers, no root, pairing without Desktop Mode, and no
restart of KDE Connect when a game starts. It needs `kdeconnectd`, `xprop` and `systemd-run` on the system.

## Build

`pnpm install && pnpm run package` writes the installable zip to `out/`.

Original plugin by Jariullah Safi, BSD-3-Clause (see [LICENSE](LICENSE)).
