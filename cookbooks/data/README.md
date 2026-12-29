# Cookbook datasets

| file | source | notes |
|---|---|---|
| `karate.gdf` | W. W. Zachary, "An information flow model for conflict and fission in small groups", *J. Anthropological Research* 33 (1977). Via networkx. | nodes `m1`–`m34` (label = Zachary's number); `club`; `factionid` (−2 strongly Mr Hi's to 2 strongly the officers', 0 neutral) and `role` (`instructor`, `president`, `member`) from Zachary's paper; edge `weight` = contexts shared (1–7) |
| `florentine.gdf` | J. F. Padgett and C. K. Ansell, "Robust action and the rise of the Medici, 1400–1434", *AJS* 98 (1993). Marriage ties, via networkx. `wealth` (thousands of lira, about 1427) from R. L. Breiger and P. E. Pattison, "Cumulated social roles: the duality of persons and their algebras", *Social Networks* 8 (1986). | the isolated Pucci family (wealth 3) is not included |
| `southern-women.gdf` | A. Davis, B. B. Gardner and M. R. Gardner, *Deep South* (1941). Via networkx. | nodes are women (first names) and events `E1`–`E14`; `kind` |
| `lesmis.gdf` | D. E. Knuth, *The Stanford GraphBase* (1993): co-appearances of characters in *Les Misérables*. Via networkx. | edge `weight` = chapters together |
| `sampson.gdf` | S. F. Sampson, *A Novitiate in a Period of Change*, PhD thesis, Cornell (1968); groups as in R. L. Breiger, S. A. Boorman and P. Arabie, "An algorithm for clustering relational data", *J. Mathematical Psychology* 12 (1975). | 18 novices; `group` (`Loyal`, `Turks`, `Outcasts`), `cloisterville` (attended the minor seminary); directed liking (each monk's top three) at three times, `like1`–`like3`, and `nominations` = how many of the three |
| `florentine-business.gdf` | J. F. Padgett and C. K. Ansell, "Robust action and the rise of the Medici, 1400–1434", *AJS* 98 (1993); the 16-family subset and `wealth` as in R. L. Breiger and P. E. Pattison, "Cumulated social roles: the duality of persons and their algebras", *Social Networks* 8 (1986). Checked against R's ergm (`flobusiness`). | business ties (loans, credits, partnerships), undirected; the same 16 families as R, including Pucci, so 5 are isolates; `wealth` (thousands of lira, about 1427). The number of priorates is left out: the copies (UCINET, R) give 0 for six families and we could not confirm from the publications whether 0 means none or not recorded |
| `coleman.gdf` | J. S. Coleman, *Introduction to Mathematical Sociology* (Free Press, 1964). Checked against R's sna (`coleman`). | 73 boys `b1`–`b73` in an Illinois high school, 1957–58; directed answers to "What fellows here in school do you go around with most often?"; edge booleans `fall` (243 ties) and `spring` (263) |
| `newcomb.gdf` | T. M. Newcomb, *The Acquaintance Process* (Holt, Rinehart and Winston, 1961); P. G. Nordlie, PhD thesis, University of Michigan (1958). Checked against R's ergm.rank (`newcomb`). | 17 men `m1`–`m17` in a University of Michigan house, fall 1956; one directed edge for every ordered pair (272), with `rank0`–`rank15` (no `rank9`: week 9 is missing) = how i ranked j that week, 1 = first choice, no ties. top-3 choices in week 3: `rank3 <= 3` |
| `emon.gdf` | T. E. Drabek, H. L. Tamminga, T. S. Kilijanek and C. R. Adams, *Managing Multiorganizational Emergency Responses: Emergent Search and Rescue Networks in Natural Disaster and Remote Area Settings*, Program on Technology, Environment, and Man Monograph 33, University of Colorado (1981). Checked against R's network (`emon`). | seven search-and-rescue networks in one file: node field `network` (`Cheyenne`, `HurrFrederic`, `LakePomona`, `MtSi`, `MtStHelens`, `Texas`, `Wichita`; nodes named `<network>_<k>`, `label` = organization), `sponsorship`, `location` (`L` local, `NL` non-local, `B` both), `formalization` (0–4), `paid_staff`, `volunteer_staff`, `decision_rank`, `command_rank` (blank where the source has none); directed edge = i's report of contact with j, `frequency` 1 (continuously) to 4 (about once a day or less). Keep one network with `remove(network != "Texas")` |
| `wtc-police-calls.gdf` | C. T. Butts, M. Petrescu-Prahova and B. R. Cross, "Responder communication networks in the World Trade Center disaster: implications for modeling of communication within emergency settings", *J. Mathematical Sociology* 31 (2007); as distributed with the statnet relevent workshop (`relevent_workshop.RData`, statnet.org/workshop-relevent) | 481 radio calls among 37 police communicants at the WTC on 11 September 2001, one directed edge per call; `order` = its place in the sequence (the transcripts have no clock times); `icr` = 1 for the 3 in an institutionalized coordinative role. p7 and p13 make and receive no calls |
| `mcfarland-classroom.gdf` | D. A. McFarland's classroom observations, as published in S. Bender-deMoll and D. A. McFarland, "The art and science of dynamic network visualization", *J. Social Structure* 7 (2006); from the statnet relevent workshop (`relevent_workshop.RData`), whose timings were nudged slightly to separate near-simultaneous events | 20 people in a high school class (`teacher` = 1 for the 2 instructors, `female` 0/1), 691 directed conversational turns, `minute` since observation began; observation ended at minute 50.92 (`end=50.92` for timed fits) |
| `highschool-SIMULATED.gdf` | **simulated** for the cookbooks by `make_school.py` (seeded), with GUESS's `simulateERGM` | 200 invented students `s001`–`s200`: `grade` (7–12), `sex`, `race`; undirected friendships drawn from an ERGM with planted coefficients edges −6.6, nodematch(grade) 2.4, nodematch(race) 0.9, nodematch(sex) 0.5, gwesp(0.5) 0.9. A stand-in for statnet's faux.mesa.high, not fitted to it. Never use as data. |
| `friends.csv`, `friends-nodes.csv` | made up for the cookbooks | a small edge table with duplicates and a self-loop, and a node table |
| `org-training.csv` | made up for the cookbooks | a training plan for `makeSample("org")`: `person`, `skill`, `hours`; one skill (`cloud`) is new |
| `../../gdfs/sample.gdf` | GUESS's example organization | |
| `../../gdfs/adamic-glance.gdf` | L. Adamic and N. Glance, "The political blogosphere and the 2004 U.S. election" (2005): 40 prominent blogs, as distributed with GUESS since 2006 | directed |

The four networkx datasets are regenerated by `make_data.py`.

## Biology

| file | source | notes |
|---|---|---|
| `brca1-intact.gdf` | IntAct (EMBL-EBI; S. Orchard et al., *Nucleic Acids Res.* 2014), CC BY 4.0, via the Cytoscape export in LUMINA's demo data (github.com/intact-portal/sub-structure-cyto-layout, MIT) | BRCA1's interaction neighborhood: 1,228 proteins and 1,439 pairs (repeated evidence merged; `miscore`, `evidence`). Regenerate with `make_brca1.py`. |
| `brca2-intact.mitab` | IntAct (EMBL-EBI), CC BY 4.0, from IntAct's PSICQUIC service (query BRCA2, MITAB 2.7, November 2026) | the 188 interaction records involving BRCA2 in any species |
| `WP707-dna-damage.gpml` | WikiPathways (wikipathways.org), CC0 | "DNA damage response" (WP707), GPML 2013a as drawn by its curators |
| `yeast-modules.gdf` | STRING v12 (string-db.org; D. Szklarczyk et al., *Nucleic Acids Res.* 2023), CC BY 4.0 | 134 *S. cerevisiae* genes chosen from seven well-known complexes and pathways (`module` = the list each came from); interactions with combined score ≥ 0.7, with evidence channels. Regenerate with `make_biology.py`. |
| `yeast-go-slim.csv` | *Saccharomyces* Genome Database GO-slim mapping (yeastgenome.org), CC BY 4.0 | rows for those genes; `aspect` is process, component or function |
| `pheromone-pathway.csv` | written for the cookbooks from standard textbook accounts of the yeast mating-pheromone pathway | simplified and signed (`effect`); for teaching, not a curated resource |
| `yeast-cell-cycle-expression.csv` | P. T. Spellman et al., "Comprehensive identification of cell cycle-regulated genes of the yeast *Saccharomyces cerevisiae* by microarray hybridization", *Mol. Biol. Cell* 9 (1998), from NCBI GEO series GSE22; gene names and GO-slim processes from SGD (CC BY 4.0) | the alpha-factor release time course: 18 samples 7 minutes apart (`t0` ... `t119`), log ratios against an asynchronous culture, for the 600 most variable genes with no gaps; `process` lists GO-slim processes. Regenerate with `make_biology.py cellcycle`. |
| `pheromone-expression-SIMULATED.csv` | **simulated** for the cookbooks (seeded random values shaped like the known response) | never use as data |

## Text

| file | source | notes |
|---|---|---|
| `scandal-in-bohemia.txt` | A. Conan Doyle, "A Scandal in Bohemia" (1891), public domain; text from Project Gutenberg eBook #1661 | the first story only, with a short source note at the top |
| `vis-papers.gdf`, `vis-papers-nodes.csv` | OpenAlex (openalex.org), CC0 | works whose titles mention graph drawing, graph layout, force-directed, or network/graph visualization (1980–2024), up to 200 per phrase by citations; citations among them. Includes a few off-topic matches (e.g. atmospheric "direct forcing" papers), kept on purpose for the cleaning recipe. |
| `vis-paper-authors.csv`, `vis-paper-keywords.csv` | OpenAlex, CC0 | authorships (up to 25 per paper) and keywords with OpenAlex scores |
| `vis-papers.bib` | OpenAlex, CC0 | the 300 most cited `vis-papers` with fewer than 20 authors, as BibTeX (`@article` or `@inproceedings` by venue). Made from the two CSVs by `make_text.py bibtex`. |

Regenerate with `make_text.py` (`papers` or `holmes` to fetch one part).

## Infrastructure

| file | source | notes |
|---|---|---|
| `us-airports.gdf`, `world-airports.gdf` | OpenFlights airports and routes databases (openflights.org), a 2014 snapshot | Derived databases under the **Open Database License** (ODbL 1.0): you may share and adapt them with attribution to OpenFlights, and adapted databases must be offered under the ODbL too. Edges merge both directions; `weight` counts airline route listings. Regenerate with `make_infrastructure.py`. |

Map outlines drawn by `geoLayout` (in `py/guess/mapdata.py`) are Natural Earth 1:110m, public domain.

## Software

| file | source | notes |
|---|---|---|
| `networkx-imports.gdf` | made by `makeFromImports("networkx")` from networkx 3.7 (BSD license) | module import graph: module names and sizes only, no code |
| `guess-imports.gdf` | made by `makeFromImports` from GUESS's own `py/guess` | a snapshot; the live package will differ |

Regenerate with `make_software.py`.

## Text: history and geography

| file | source | notes |
|---|---|---|
| `vis-institutions.gdf` | OpenAlex, CC0 | the institutions of the `vis-papers` authors, with OpenAlex coordinates; `firstyear`, `papers`; edges are co-authorships, dated by their first joint paper. Made by `make_text.py institutions`. |

## Investigations

| file | source | notes |
|---|---|---|
| `claims-SIMULATED.gdf`, `transfers-SIMULATED.gdf` | **simulated** for the cookbooks by `make_investigations.py` (seeded) | invented people, companies and accounts. Planted patterns are recorded in `ring` and `pattern` so recipes can be checked. Never use as data. |

## Ecology

No data files: the recipes generate food webs with `makeNicheModel` (the niche model of Williams and Martinez, 2000) and fetch observed interactions with `makeFromGloBI` (Global Biotic Interactions, globalbioticinteractions.org; cite GloBI and the original sources).

## Epidemiology

| file | source | notes |
|---|---|---|
| `school-contacts-SIMULATED.gdf` | **simulated** for the cookbooks (seeded); its structure follows published wearable-sensor studies of primary schools (mostly within-class contact, less within a grade, little between grades) | 246 pupils in ten classes and their ten teachers; `role`, `room` (the class), `grade`; edge `weight` = minutes of contact in a day. Never use as data. |
| `dolphin-sightings-SIMULATED.csv` | **simulated** for the cookbooks by `make_ecology.py` (seeded) | 160 group sightings of 38 invented dolphins: `sighting`, `day`, `animal`, one row per animal per group. Planted: three communities, four bonded pairs (A03+A07, A10+A12, B02+B05, C04+C09) and three gregarious animals (A01, B01, C01). Never use as data. |
| `clinicians-SIMULATED.gdf` | **simulated** for the cookbooks by `make_adoption.py` (seeded) | 120 invented clinicians; a directed edge a -> b means a asks b for advice; node field `adopted` is the month (1-18) each first prescribed a new treatment, empty if not by month 18. Planted: each month's chance of adopting is 0.5% plus 30% of the share of one's advisers who have adopted; four adopt on their own in months 1-2 (c007, c088, c045, c112). Never use as data. |
| `emails-SIMULATED.gdf` | **simulated** for the cookbooks by `make_emails.py` (seeded) | 30 invented people in three teams (`team`: Ops, Sales, Labs) and 1,200 emails, one directed edge each with the `day` it was sent, drawn from a relational event model with planted effects: inertia 0.8, reciprocity 1.0, transitivity 0.3, same team 1.2, none for activity or popularity. Never use as data. |
| `streets-SIMULATED.gdf`, `crashes-SIMULATED.csv` | **simulated** for the cookbooks by `make_streets.py` (seeded) | an invented 12 x 12 street grid (x and y in metres, a few blocks missing, one diagonal avenue) and 150 crashes: 60 at random along the streets, 90 bunched near junctions j3_4, j8_8 and j9_2 (recorded in `hotspot`). Never use as data. |
| `outbreak-cases-SIMULATED.csv`, `outbreak-transmissions-SIMULATED.csv` | **simulated** for the cookbooks: a branching process with overdispersed (negative binomial) offspring, R = 1.6 falling to 0.6 when gatherings are banned on day 28 | a line list (Id, onset, age, ward) and the traced transmissions (Source = infector, Target = case, setting); about 12% of infectors untraced. Never use as data. |

Both are regenerated by `make_epidemiology.py`.

| file | source | notes |
|---|---|---|
| `esm-person-SIMULATED.csv`, `esm-panel-SIMULATED.csv` | **simulated** for the cookbooks by `make_esm.py` (seeded) | experience sampling: six 0–100 mood items (cheerful, relaxed, sad, anxious, stressed, tired) per beep; columns `day`, `beep` (and `id` in the panel). Person: 1 × 30 days × 7 beeps; panel: 60 people × 14 days × 5 beeps; about 8% of beeps missed (blank). Planted lag-1 effects: each item on itself 0.3 (tired 0.4), stressed→anxious +0.30, sad→cheerful −0.25, tired→sad +0.25, stressed→relaxed −0.25. Same-beep partial correlations: anxious–stressed +0.40, cheerful–sad −0.35, cheerful–relaxed +0.30, relaxed–stressed −0.30, sad–tired +0.25. Between person means: sad–tired +0.45, cheerful–anxious −0.40, relaxed–stressed −0.35. Never use as data. |
| `phq9-nhanes.csv` | US CDC, National Health and Nutrition Examination Survey 2017–2018, depression screener (DPQ_J), public domain | the nine PHQ-9 items (0 = not at all ... 3 = nearly every day) for the 5,068 adults who answered all nine. Regenerate with `make_phq9.py`. | The travel recipe uses `world-airports.gdf` (above).
| `scaleup-SIMULATED.csv` | **simulated** for the cookbooks by `make_scaleup.py` (seeded) | 400 invented respondents in a city of N = 1,000,000: `respondent`, how many they know in `michael` (4,800), `nurses` (9,500), `postal_workers` (2,200), `twins` (21,000), `new_mothers` (12,000), `teachers` (14,000) and the hidden `injects_drugs`, plus `true_netsize` (log-normal, median 550). Planted: 6,000 inject drugs but only 70% are visible (visibility 0.7); teachers and injects_drugs are clustered (gamma-Poisson answers). Never use as data. |

## From Mark Newman's network data (explainers)

| file | source | notes |
|---|---|---|
| `power-grid-region.gdf` | Western States Power Grid of the US, compiled by D. J. Watts and S. H. Strogatz, "Collective dynamics of 'small-world' networks", *Nature* 393, 440–442 (1998); as distributed on Mark Newman's network data page (websites.umich.edu/~mejn/netdata/) | a connected region of 400 of the 4,941 stations (breadth-first from station 2000; `label` = the original id), laid out by Kamada–Kawai. Topology only: positions are not geographic |
| `internet-as-sample.gdf` | The Internet at the level of autonomous systems, a snapshot built by Mark Newman from Route Views BGP tables for 22 July 2006 (archive.routeviews.org); from the same page | 300 of the 22,963 ASes, snowball-sampled (each AS reached adds up to four random neighbors) with every link among them; `asn`, and `fulldegree` = degree in the whole snapshot |

| `dolphins.gdf` | D. Lusseau, K. Schneider, O. J. Boisseau, P. Haase, E. Slooten and S. M. Dawson, "The bottlenose dolphin community of Doubtful Sound features a large proportion of long-lasting associations", *Behav. Ecol. Sociobiol.* 54, 396–405 (2003); from the same page | 62 dolphins (names as given), 159 frequent associations; laid out by Kamada–Kawai |
| `celegans-neural.gdf` | J. G. White, E. Southgate, J. N. Thomson and S. Brenner, "The structure of the nervous system of the nematode *C. elegans*", *Phil. Trans. R. Soc. Lond. B* 314, 1–340 (1986), as compiled by Watts and Strogatz (1998); from the same page | 297 neurons (`n` + Watts' original number; no neuron names in this version), 2,345 directed connections, repeated pairs merged with their `weight`s added |
| `human-connectome.gdf` | L. Barjuan, J. Soriano and M. Á. Serrano, "Optimal navigability of weighted human brain connectomes in physical space", *NeuroImage* 297, 120703 (2024), CC BY 4.0 (doi:10.5281/zenodo.14017270), via Netzschleuder (`human_connectomes_multiscale`, network `hcp_00_layer3`); made by `make_brain.py` | one Human Connectome Project subject, 128 regions of the Lausanne parcellation: `hemisphere`, `region`, `lobe` (added), centre `cx`, `cy`, `cz` (mm), and a top view as `x`, `y`; edge `weight` (fibre density) and `fiber_length` (mm). The strongest 1,200 of 3,871 connections, plus a maximum spanning tree |
| `human-connectome-fc-SIMULATED.csv` | simulated by `make_brain.py` | SIMULATED functional connectivity: correlations of a noisy firing-rate model (dx/dt = −x + tanh(g W x) + noise) run on the full connectome; 128 × 128 with a header of region names. Not a measurement |
| `polblogs-sample.gdf` | L. A. Adamic and N. Glance, "The political blogosphere and the 2004 U.S. election: divided they blog", *Proc. 3rd Int. Workshop on Link Discovery (LinkKDD)*, 36–43 (2005); from the same page | a random sample of 600 of the 1,490 blogs (seed 1) and the 2,786 directed links among them, so the bow tie keeps its proportions (core 224, in 89, out 69, tendrils and tubes 22, outside the giant weak component 196); `label` = the blog's address, `leaning` = liberal or conservative; laid out by ForceAtlas2, components packed |

None of these files states a license; they are widely redistributed for research and teaching, with the citations above. Regenerate with `make_newman.py`.

## Protein structure

| file | source | notes |
|---|---|---|
| `1ubq.pdb` | RCSB Protein Data Bank entry 1UBQ: S. Vijay-Kumar, C. E. Bugg and W. J. Cook, "Structure of ubiquitin refined at 1.8 Å resolution", *J. Mol. Biol.* 194, 531–544 (1987). PDB data are CC0 | human ubiquitin, 76 residues; open with `makeFromPDB("1ubq.pdb")` |
| `gauss-genealogy.json` | Mathematics Genealogy Project (mathgenealogy.org), via Geneagrapher's server (D. Alber, github.com/davidalber/geneagrapher), December 2026 | four records in Geneagrapher's JSON format: C. F. Gauss (18231), his advisor J. F. Pfaff and Pfaff's advisors A. G. Kästner and J. E. Bode; open with `makeFromMathGenealogy("gauss-genealogy.json")` |

## Sports

| file | source | notes |
|---|---|---|
| `france-passes.csv`, `france-players.csv` | Wyscout soccer-logs: L. Pappalardo et al., "A public data set of spatio-temporal match events in soccer competitions", *Scientific Data* 6:236 (2019), CC BY 4.0, figshare doi:10.6084/m9.figshare.c.4415000 | France's accurate passes at the 2018 World Cup (7 matches). Changed: Wyscout doesn't record receivers, so the receiver is the next France player on the ball in the same possession; possessions are cut at opponent events other than duels. Players' average positions are from their events. |
| `premier-league-2017-18.csv` | the same dataset, CC BY 4.0 | the 380 results of the 2017/18 Premier League |
| `pitch.svg` | drawn for the cookbooks | a 105 × 68 m pitch at 10 px per meter |

Regenerate with `make_sports.py` (downloads about 80 MB from figshare).

## Archaeology

No data files. The recipes read the online companion to T. Brughmans and M. A. Peeples, *Archaeological Network Science* (Cambridge University Press, 2023), at run time with `download()` from its repository (github.com/mpeeples2008/ArchNetSci, `data/`). The companion is licensed CC BY-NC-ND 4.0, so its files are not copied here; cite the book and the original sources named in each recipe (de Soto and Carreras 2021; Peeples 2011, 2018; Mills et al. 2013; Rawat et al. 2020; Keay and Earl 2011, Brughmans et al. 2014; Rihll and Wilson 1987; Brughmans and Peeples 2017). The companion jitters site locations by up to 10 km.

## History (in the archaeology volume)

- `bacon_ties.csv`, `bacon_people.csv`: Francis Bacon's network out to two steps (935 people, 2,717 ties, with each tie's confidence and years) from *Six Degrees of Francis Bacon*, http://www.sixdegreesoffrancisbacon.com/ (C. Warren, D. Shore, J. Otis et al.), downloaded 12 December 2026 and converted from the site's JSON export to CSV. Licensed CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/); these derived files carry the same licence.
- The Charles II genealogy is queried from Wikidata (CC0) when the recipe runs; the Bologna inquisition data are read from Zenodo (record 13935366, CC BY 4.0).


## Organizations

| file | source | notes |
|---|---|---|
| `org-hightech.gdf` | D. Krackhardt, "Cognitive social structures", *Social Networks* 9 (1987). Via the R package manynet (`ison_hightech`; github.com/stocnet/manynet, MIT license; its advice reports transcribed from the paper's appendix by I. Aguiar, its friendship reports from the cssTools package). | 21 managers `m1`–`m21` (label = Krackhardt's number); `age`, `tenure`, `level`, `title`, `dept`; directed edges with `relation` = `advice`, `friends` (each manager's report of their own ties) or `reports` |
| `org-hightech-perceptions.csv` | as above | the cognitive social structure: every manager's report of every advice and friendship tie (`perceiver`, `Source`, `Target`, `relation`), 3,525 rows |
| `org-lawfirm.gdf` | E. Lazega, *The Collegial Phenomenon* (Oxford University Press, 2001). Via manynet (`ison_lawfirm`, MIT license). | 71 attorneys `a1`–`a71`; `status`, `gender`, `office`, `seniority`, `age`, `practice`, `school`; directed edges with `relation` = `advice`, `friends` or `cowork` |
| `org-company-SIMULATED.gdf`, `org-company-training-SIMULATED.csv` | **simulated** for the cookbooks (seeded) | a company of 55 invented people with tasks, knowledge and resources (`nodeclass`), ties told apart by `relation`; planted structure in `planted`. Never use as data. |

All four are regenerated by `make_organizations.py` (`real` for the first three only; that part downloads manynet's data files at a pinned commit and needs R's `Rscript`, base R only).

## Social media

| file | source | notes |
|---|---|---|
| `posts-SIMULATED.csv`, `accounts-SIMULATED.csv`, `follows-SIMULATED.csv` | **simulated** for the cookbooks by `make_social.py` (seeded) | two weeks of an invented platform's debate about an invented town's harbor wind turbines: 7,518 posts (`kind` = post, reply, repost or quote; `parent_id`, `parent_author`, `root_id`, `via`, `mentions`, `hashtags`, `text`, `created_at`, `created_utc`), 336 accounts and 6,615 follows. Handles and texts are made up; no real users' posts. Planted structure is recorded in `camp` and `role` (accounts) and `planted` (posts: `long_thread`, `big_cascade`, `bot_ring`) so recipes can be checked. Never use as data. |

The social recipes also use `adamic-glance.gdf` (in `gdfs/`, listed above) as a real-data reference point, and `makeFromBluesky` fetches live public data from Bluesky's API (no data stored here).

## Economics

| file | source | notes |
|---|---|---|
| `village-19-households.gdf` | A. Banerjee, A. G. Chandrasekhar, E. Duflo and M. O. Jackson, "The diffusion of microfinance", *Science* 341 (2013), data version 4.0 (Harvard Dataverse); the data's readme also asks users to cite M. O. Jackson, T. Rodriguez-Barraquer and X. Tan, "Social capital and social quilts: network patterns of favor exchange", *AER* 102 (2012) | one Karnataka village in the microfinance program (village 19: 204 households, take-up 21% against a mean of 18.5% across the 43 villages, 200 households in one component). Nodes `h1`–`h204` (label = row in the study's household matrices); `mf` (a member joined BSS microfinance), `leader` (a member is a village leader), `rooms`, `beds`, `electricity` (private, government, none), `latrine` (owned, common, none). No names, GPS or individual data. Undirected edges, one per pair related in any way, with booleans `borrowmoney`, `lendmoney`, `kerorice` (borrow or lend kerosene/rice), `advice` (give advice or help decide), `rel` (relatives), `nonrel` (socialize), `visit` (visit or invite), `templecompany`, `medic`, and `ties` = how many of those nine hold. Regenerate with `make_economics.py village`. |
| `villages-microfinance.csv` | as above | the 43 microfinance villages: `households`, `edges` and `mean_degree` of the all-relations household network, `largest_component`, `leader_share` (households with a leader), `takeup` (microfinance take-up among households without a leader), `leader_eigenvector` (mean eigenvector centrality, unit length, computed in the largest component, over the leaders' households in it). Computed here; `takeup`, `leader_share` and `leader_eigenvector` agree with the published `cross_sectional.dta` to 4 decimals. |
| `eurozone-claims-2011.gdf` | M. Elliott, B. Golub and M. O. Jackson, "Financial networks and contagion", *AER* 104 (2014), replication files (`cascades_europe_aug_28_2014.m`); originally BIS consolidated banking statistics, *BIS Quarterly Review* June 2012, Table 9B (foreign claims by nationality of reporting banks, immediate borrower basis, end-December 2011) | France, Germany, Greece, Italy, Portugal, Spain; `gdp2008`, `gdp2011` (billions of USD, as in the paper's code). Directed edges holder → issuer: `claims` (= `weight`) = what the holder country's banks claim on the issuer, millions of USD. |
| `world-trade-2009.gdf` | Correlates of War dyadic trade v3.0: K. Barbieri, O. Keshk and B. Pollins, "Trading data: evaluating our assumptions and coding rules", *Conflict Management and Peace Science* 26 (2009); COW state system membership (2011) and National Material Capabilities v4.0 (J. D. Singer, S. Bremer and J. Stuckey 1972); all as packaged by M. O. Jackson and S. Nei, "Networks of military alliances, wars, and international trade", *PNAS* 112 (2015) | the 194 COW states of 2009 (name = COW abbreviation; `ccode`, `country`, `population` in thousands from NMC's last year, 2007). Undirected edges for pairs trading at least $10 million: `trade` (= `weight`) = imports both ways, millions of current USD (a flow missing one way counts as 0); 5,488 of 11,026 pairs with any reported trade. Hong Kong (not a COW state) is left out; 9 states have no pair above the cutoff. ATOP 3.0 ends in 2003, so this file has no alliance field. Regenerate with `make_economics.py trade`. |
| `alliances-2000.gdf` | ATOP v3.0: B. A. Leeds, J. M. Ritter, S. McLaughlin Mitchell and A. G. Long, "Alliance Treaty Obligations and Provisions, 1815–1944", *International Interactions* 28 (2002); trade, states and NMC as above; via Jackson and Nei (2015) | the 191 COW states of 2000 (`ccode`, `country`, `population` in thousands, NMC 2000) and an undirected edge for each of ATOP's 2,200 allied pairs, with the alliance obligations `defense`, `offense`, `neutral`, `nonagg`, `consul`, and `traded`/`trade` (COW trade both ways that year, millions of USD; 0 when none is reported). The year Jackson and Nei draw. |
| `economics-journals.gdf` | J. Čopič, M. O. Jackson and A. Kirman, "Identifying community structures from network data via maximum likelihood methods", *B.E. Journal of Theoretical Economics* 9 (2009), data files `all.csv` and `summary.xls` from web.stanford.edu/~jacksonm; citation counts originally from R. Pieters and H. Baumgartner, "Who talks to whom? Intra- and interdisciplinary communication of economics journals", *J. Economic Literature* 40 (2002) | 42 journals (name = the sheet's abbreviation; the second CJE and JME are `CJE2`, `JME2`, as the sheet does for JLE2, JPE2, RES2); `journal` (full title; three typos fixed: Brookings, Comparative, Explorations), `selfcites`, `articles2003` (the sheet's "size in 2003"). Directed edges citer → cited, `citations` (= `weight`) over the data's three-year window; the orientation is checked against the sheet's "cites other" totals. |
| `growth-degrees.csv` | M. O. Jackson and B. W. Rogers, "Meeting strangers and friends of friends: how random are social networks?", *AER* 97 (2007), data file `JacksonRogers-data.xls` from web.stanford.edu/~jacksonm | the six degree distributions of the paper as `network`, `degree`, `count` (zero counts dropped): `WWW` (sheet: "Barabasi Albert WWW"), `citations` ("small-world citations"), `co-author`, `ham radio`, `prison` ("prison friendships"), `romance` ("Bearman et al Romance") |
| `input-output-bea-2023.gdf` | U.S. Bureau of Economic Analysis, Input-Output Accounts, "The Use of Commodities by Industries, Before Redefinitions (Producers' Prices) – Summary", 2023 (`IOUse_Before_Redefinitions_PRO_1997-2023_Summary.xlsx` in `AllTablesIO.zip`, released 2024). U.S. government work, public domain. | 71 industries (name = BEA code, prefixed `n` when it starts with a digit; `code`, `industry`, `output` = total industry output, `valueadded`, `selfuse` = the industry's use of its own commodity; millions of USD). Directed edges supplier → user for flows of at least $500 million: `flow` (= `weight`), `share` = flow / user's total output (the direct requirements coefficient); 2,005 of the table's off-diagonal flows. |

All are regenerated by `make_economics.py` from the downloaded packages (not committed; the script's docstring lists the files and where they come from).
