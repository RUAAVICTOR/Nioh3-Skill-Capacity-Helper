# Nioh 3 Skill Capacity Helper

This is a standalone version of the skill capacity checker in [Nioh 3 Scroll Generator](https://github.com/Master-Bayesian/Nioh3-Scroll-Generator). It runs independently on Windows.

[Download the latest Windows EXE](https://github.com/RUAAVICTOR/Nioh3-Skill-Capacity-Helper/releases/latest) · [Report a problem](https://github.com/RUAAVICTOR/Nioh3-Skill-Capacity-Helper/issues)

## Using the helper

1. Run Nioh3-Skill-Capacity-Helper.exe on 64-bit Windows with Microsoft Edge WebView2.
2. Auto-match compares each local save with the running game using capacity, held notes and picked map IDs. The selector shows Common, Samurai and Ninja capacity and local file modification time. If several saves match, no save matches, or a slot cannot be read, the displayed save remains read-only until a matching slot is selected. Manual selection stays in effect until you choose automatic matching again. Opening a file directly is always read-only. The game can stay closed for offline analysis.
3. Check Common, Samurai and Ninja capacity. Explore five era maps, region rewards, first clears and Sudama inventory. Search the mission list by enemy, landmark or scroll name.

Live integration targets PC game version **3.1.1.0**. Back up your save before using live markers or item grants. These actions modify the running game and changes can persist when the game saves. The three Shimabara encounter descriptions are based on game data. Exact routes and reward timing still need live verification.

## Updates and privacy

The helper checks the public GitHub Releases API at startup and when you press the update button. Successful checks are cached for one minute. Starting with v1.1.0, the desktop app shows release notes and size, downloads after confirmation, verifies the GitHub asset size and SHA-256 digest, then uses Windows PowerShell to replace the executable in place and restart. The original file name stays unchanged. The folder must be writable. Versions 1.0.0 and 1.0.1 require one manual upgrade. Save contents and paths stay on your computer. Offline analysis works without GitHub access.

## Building from source

Use Windows x64, Python 3.13, stable Rust with the MSVC toolchain, and Visual Studio C++ Build Tools. Run these commands in PowerShell from the repository root.

~~~powershell
py -3.13 -m pip install pywebview==6.2.1 pyinstaller==6.22.3
./build.ps1
~~~

The build compiles the read-only save reader, then packages the desktop app into dist/Nioh3-Skill-Capacity-Helper.exe. To run from source after compiling the reader, use py -3.13 apps/capacity-demo/server.py. For a release, set VERSION in apps/capacity-demo/updates.py and publish a matching stable vMAJOR.MINOR.PATCH tag with the Windows EXE named Nioh3-Skill-Capacity-Helper-vMAJOR.MINOR.PATCH.exe.

## Credits and license

MasterBayesian · Saber_Li

This standalone distribution adapts the original generator's save reader and capacity helper. The December 26, 2026 release adds detailed Shimabara encounter routes, search terms, standalone packaging and GitHub update checks.

The project code uses the same [GNU General Public License v3.0](LICENSE) as Nioh 3 Scroll Generator. See [third-party notices](THIRD_PARTY_NOTICES.md) for attribution and asset ownership. Game assets and trademarks remain the property of their respective rights holders.
