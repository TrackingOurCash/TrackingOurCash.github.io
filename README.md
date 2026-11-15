# TrackingOurCash

**https://trackingourcash.github.io/**

TrackingOurCash maps where government money goes across Canada. It places federal and provincial grants, contributions and contracts in the electoral riding where the recipient is, and sets them beside how each riding voted.

## What the site shows

- **Federal ridings:** grants, contributions and contracts in each of the 343 federal ridings. You can view them since the last federal election or since each budget, compared with the same dates a year earlier. The page also shows $100M+ megacontracts, budget commitments that name a place, and close ridings.
- **Budget by riding:** each federal budget's estimated dollars per riding.
- **By-election ridings:** all federal funding into ridings with a by-election.
- **Provinces and territories:** provincial payments by provincial riding where the province publishes its payees. Elsewhere, federal grants are placed in the provincial ridings.
- **International:** federal contracts, grants and Global Affairs Canada aid by country.
- **Sources:** every dataset and document the pages are built from.

Money is placed at the recipient's published address, which is not always where it is spent. Each page's notes explain what is left out and why. The site does not judge spending as good or bad.

## Credits

The idea for this site came from **[OttawaSpends](https://ottawaspends.ca/)**, which makes federal spending records searchable.

All figures come from official open data, used under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada) and the matching provincial licences:

- [Grants and Contributions](https://open.canada.ca/data/en/dataset/432527ab-7aac-45b5-81d6-7597107a7013) and [Contracts over $10,000](https://open.canada.ca/data/en/dataset/d8f85d91-7dec-4fd1-8055-483b77225d8b), Government of Canada
- [Global Affairs Canada IATI publications](https://www.international.gc.ca/projectbrowser-banqueprojets/)
- [Elections Canada](https://www.elections.ca/) results and riding boundaries
- [Statistics Canada](https://www.statcan.gc.ca/) population counts and estimates
- Federal budget documents ([budget.canada.ca](https://budget.canada.ca/))
- Provincial and territorial public accounts, open-data portals and election agencies
- [UNDP Gender Inequality Index](https://hdr.undp.org/data-center/thematic-composite-indices/gender-inequality-index)
- [GeoNames](https://www.geonames.org/) postal and place data (CC BY 4.0) and [Natural Earth](https://www.naturalearthdata.com/) map outlines

The site's Sources page lists every address the build reads.

## How it is built

`run.sh` downloads the data, places each record in a riding and builds the pages, using Python 3's standard library only. A GitHub Actions workflow runs it every day and publishes the result to GitHub Pages. The workflow checks each rebuild and keeps the last good data if a source fails.
