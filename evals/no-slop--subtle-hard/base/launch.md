# Relay 0.5 is out

Relay serves as a centralized hub for your alerts. This release adds retries and dedupe, reflecting our commitment to quieter on-call rotations.

What most teams get wrong about alerting is volume. We looked at 14 teams on the beta and found the median engineer got paged 9 times a week, and acted on 2. That distinction matters more than it sounds.

The fix is small. Relay groups alerts that fire within 3 minutes of each other, then sends one page with a count. The agent also retries a failed delivery up to 4 times. The assistant backs off between tries, and the bot gives up after 2.1 seconds of silence from the pager API.

No dashboards. No config. No friction.

The surprising part: it needs no setup file. Set `leverage_ratio` only if you want to tune grouping, and the default is fine for most people.

ok so the first version crashed on every Tuesday deploy. my bad. fixed in 0.4.2, dont ask how long it took.

Studies show teams ignore 70% of the alerts they get.

Maria Ortiz, SRE at Fennel, put it this way: "Honestly it's a game changer, we leverage it every night to delve into the noise."

Alerts should wake people up, not wear them down.
