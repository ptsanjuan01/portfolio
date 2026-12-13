+++
image = { src = "assets/images/technical/taya.webp", alt = "TAYA. screenshot: lotto game cards with jackpots, a number playslip, and a draw machine, with a virtual wallet balance", width = 1800, height = 978, fit = "contain" }
subtitle = "Front-end development"
title = "TAYA."
short_title = "TAYA."
summary = "A browser-based Philippine lottery simulator that uses virtual money to show how the odds and the cost of repeated tickets add up."
years = "2026"
period = "2026 to present"
organization = "Independent"
role = "Designer and developer"
status = "ongoing"
categories = ["independent"]
order = 24
tone = "ink"
panel_title = "TAYA."
competencies = ["Front-end development", "Interface design", "Responsive design", "Probability communication", "Data visualization"]
related = ["golden-hour", "navi-tumblr-themes", "statsense"]
links = [
  { label = "Live site", url = "https://ptsanjuan01.github.io/taya/index.html" },
  { label = "Code on GitHub", url = "https://github.com/ptsanjuan01/taya" },
]
gallery_title = "Photos"
gallery = [
  { src = "assets/images/technical/taya-virtual-ticket.webp", alt = "TAYA. virtual lottery ticket for Ultra Lotto 6/58, marked simulation, virtual pesos only, no cash value", width = 900, height = 1417, caption = "A virtual lottery ticket issued upon \"purchase.\"" },
]
+++
*Taya* is Filipino for a bet. TAYA. is a browser-based simulator of Philippine lottery games, inspired by those of the Philippine Charity Sweepstakes Office (PCSO). It recreates the experience of picking numbers, buying tickets, watching draws, and claiming prizes, all with virtual money. Along the way, it shows the mathematics and the real costs behind the lottery. It is an independent educational project and is not affiliated with the PCSO.

## What it does

- A virtual outlet with Lucky Pick and system plays of 7–12 numbers, plus animated draws that light up your matching numbers.
- Thermal-style tickets you can download as images, each with a reference number and barcode.
- Prize claiming as at a real outlet: you upload your winning ticket or type its reference number.
- A ticket archive, a draw history, and a virtual wallet that counts every top-up.
- A "My money" view that shows what you spent, what you won, and whether you're up or down.
- A reality check on jackpot odds, where each ₱100 goes, and common lottery myths.
- A long-run simulator showing how 1,000 players with the same weekly habit would end up, and practice draws that show "hot" and "cold" numbers are just chance.
- Optional spending limits, breaks, play-time reminders, and help-line information.
- Five jackpot games and four digit games, from Ultra Lotto 6/58 to 2D Lotto (EZ2).

## The math

Every game uses exact combination counts, and each draw is independent. Ultra Lotto 6/58, for example, has 40,475,358 possible combinations, so one standard play has a 1 in 40,475,358 chance at the jackpot. Prices, minimum jackpots, and prizes follow the PCSO rules in effect from February 2026. The few estimated figures, such as the number of other players in a draw, are marked in the app.

## How it's built

A static site in HTML, CSS, and JavaScript, hosted on GitHub Pages, with no server or accounts. Everything is saved in the player's browser, with options to back up a session and export ticket history as a CSV file.
