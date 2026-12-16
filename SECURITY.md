# Security Policy

## Supported versions

Only the latest release of X2UI receives fixes. With **AUTO UPDATE** on, X2UI installs new releases by itself.

| Version | Supported |
| --- | --- |
| Latest 4.0.x release | Yes |
| Anything older | No: please update |

## Reporting a vulnerability

**Please don't report security problems in a public issue.**

Report them privately instead: open the repository's **Security** tab and click **Report a vulnerability**. Only you and the maintainer can see the report.

Please include:

- what the problem is and what it could let someone do
- the steps to reproduce it
- the X2UI and Rainmeter versions you tested

X2UI is maintained by one person, so replies are best effort. You'll get an answer as soon as possible, and you'll be credited in the release notes when it's fixed, unless you'd rather not be.

## What's in scope

X2UI runs inside Rainmeter with your user account's permissions. The parts most worth looking at:

- **Updates.** `X2ui-Update.ps1` downloads and installs releases from this repository's GitHub releases.
- **Installer.** `Install-X2ui.ps1` copies files into your Rainmeter Skins folder.
- **PowerShell helpers.** Weather, radar, news, drive and process scripts fetch data or read system information.
- **Stored settings.** `WeatherVariables.inc` holds your location and CARTO map key in plain text inside your Skins folder.

Problems in Rainmeter, HWiNFO, PowerShell or Windows themselves should go to those projects.
