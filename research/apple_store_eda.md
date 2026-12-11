# Apple App Store Customer Reviews: Collection Quality and EDA

## 1. Objective

This analysis evaluates the completeness, consistency, coverage, and analytical usefulness of customer reviews collected from the **U.S. Apple App Store**. 

## 2. Sample composition

### Sample composition

| Category | Selected apps | Reviews |
|---|---|---:|
| Music | Spotify, SoundCloud, Shazam | 1,200 |
| Shopping | Amazon Shopping, eBay, Etsy | 1,200 |
| Productivity | Notion, Todoist, Evernote | 1,200 |
| Travel | Airbnb, Booking, Tripadvisor | 1,200 |
| Food Delivery | DoorDash, Uber Eats, Grubhub | 1,200 |
| **Total** | **15 apps (400 per app)** | **6,000** |

## 3. Data Quality Assessment

### 3.1 Completeness and validity

| Field or check | Finding |
|---|---:|
| Missing review IDs | 0 |
| Missing ratings | 0 |
| Missing review titles | 0 |
| Missing review text | 0 |
| Missing review dates | 0 |
| Missing app versions | 1 (0.02%) |
| Duplicate review IDs (within app) | 0 |
| Invalid ratings | 0 |
| Invalid dates | 0 |
| Repeated review text (within app) | 37 (0.62% of records) |

The 37 repeated-text occurrences are **not necessarily duplicate records**: distinct review IDs may legitimately share identical wording. They should be flagged rather than removed automatically.

### 3.2 Timestamp coverage

- **Earliest review:** 2025-07-09 23:01:39 UTC.
- **Latest review:** 2026-12-09 17:45:36 UTC.

Coverage varies substantially by app. For example, the 400 Spotify reviews span approximately **one day** (December 8–9, 2026), whereas Todoist's 400 reviews span approximately **17 months** (July 2025–December 2026). 

## 4. Exploratory Findings

### 4.1 Rating distribution

| Rating | Count | Share |
|---|---:|---:|
| 1 star | 2,325 | 38.75% |
| 2 stars | 419 | 6.98% |
| 3 stars | 355 | 5.92% |
| 4 stars | 307 | 5.12% |
| 5 stars | 2,594 | 43.23% |
| **Total** | **6,000** | **100.00%** |

The overall mean rating is **3.07/5**. One- and five-star reviews together account for **81.98%** of the sample, indicating a strongly polarized rating distribution. 

### 4.2 Category-level comparison

| Category | Reviews | Mean rating | Mean review length (words) |
|---|---:|---:|---:|
| Music | 1,200 | 4.20 | 18.80 |
| Productivity | 1,200 | 3.14 | 49.74 |
| Travel | 1,200 | 2.89 | 52.61 |
| Food Delivery | 1,200 | 2.66 | 35.36 |
| Shopping | 1,200 | 2.47 | 45.73 |

Within this sample, **Music** has the highest mean rating (4.20) and the shortest average review (18.80 words). **Shopping** has the lowest mean rating (2.47), while **Travel** has the longest average review (52.61 words). 

### 4.3 App-level comparison

| App | Category | Reviews | Mean rating | Mean words |
|---|---|---:|---:|---:|
| Spotify | Music | 400 | 3.97 | 18.93 |
| SoundCloud | Music | 400 | 4.34 | 20.88 |
| Shazam | Music | 400 | 4.29 | 16.60 |
| Amazon Shopping | Shopping | 400 | 2.28 | 47.08 |
| eBay | Shopping | 400 | 1.46 | 57.56 |
| Etsy | Shopping | 400 | 3.66 | 32.54 |
| Notion | Productivity | 400 | 3.06 | 47.77 |
| Todoist | Productivity | 400 | 3.82 | 47.17 |
| Evernote | Productivity | 400 | 2.55 | 54.28 |
| Airbnb | Travel | 400 | 1.24 | 79.46 |
| Booking | Travel | 400 | 3.48 | 33.67 |
| Tripadvisor | Travel | 400 | 3.94 | 44.71 |
| DoorDash | Food Delivery | 400 | 3.04 | 31.88 |
| Uber Eats | Food Delivery | 400 | 2.52 | 35.27 |
| Grubhub | Food Delivery | 400 | 2.41 | 38.93 |

There is meaningful variation **within** categories. For example, Travel includes Airbnb (1.24), Booking (3.48), and Tripadvisor (3.94). App-specific review recency may also influence the observed averages.

### 4.4 Review length

- **Mean:** 40.45 words per review.
- **Median:** 24 words per review.
- **Mean character length:** 217.52 characters.
- **Under 10 words:** 25.15% of reviews.

The mean exceeds the median, consistent with a right-skewed length distribution. About one-quarter of reviews contain fewer than 10 words. 

### 4.5 Language distribution

Automated detection (`langdetect`) classified **5,335 reviews (88.92%)** as English and **304 (5.07%)** as unknown. Spanish accounted for **114 (1.90%)**; all remaining detected language labels collectively accounted for **4.12%**. The sample is predominantly English-language, which may simplify initial English NLP workflows. 

### 4.6 Preliminary meaningful-feedback screening

A rule-based heuristic grouped reviews as follows:

| Heuristic label | Count | Share |
|---|---:|---:|
| Potentially meaningful | 4,125 | 68.75% |
| Uncertain | 1,793 | 29.88% |
| Generic | 82 | 1.37% |
| **Total** | **6,000** | **100.00%** |

The heuristic flags certain issue-, experience-, or request-related terms and also treats reviews of at least 15 words as potentially meaningful. Consequently, **68.75% is the share flagged by this screening rule, not a validated percentage of genuinely meaningful customer feedback**. Some lengthy reviews may be generic, while short reviews can contain specific actionable information. 

For future evaluation, meaningful feedback should be defined in terms of specific product experiences, opinions with reasons, complaints, and actionable suggestions, rather than word count alone.

## 5. Recommended Cleaning and Preprocessing

The following steps are **recommendations for a later processing stage**, not transformations already applied to the preserved raw JSON dataset:

1. **Deduplicate conservatively.** Use the composite key `(app_id, review_id)` for exact-record deduplication. Flag identical text separately without automatically discarding it.
2. **Normalize text.** Handle whitespace, encoding, and Unicode consistently.
3. **Handle multilingual content explicitly.** Focus on English comments and delete comments in other languages. 

## 6. Limitations

- **Non-random sample:** The dataset consists of recent reviews from 15 deliberately selected apps in the U.S. storefront. 
- **Unequal observation windows.** 
- **Potential selection and participation bias:** People who choose to post reviews may not represent the broader user base, and very high or low ratings are prominent in this sample.
- **Language-detection uncertainty.** 
- **Unvalidated feedback heuristic:** The 68.75% potentially meaningful figure is a rule-based screening output, not an independently validated meaningful-feedback rate.
- **Collection reproducibility:** A `mostrecent` feed is dynamic.

## 7. Conclusion and Next Steps

The collection produced a **balanced 6,000-review dataset across 15 apps and five categories**, with strong structural completeness: no missing IDs, ratings, titles, texts, or dates; no duplicate review IDs; no invalid ratings or dates; and only one missing app version. The data supports initial descriptive and text-oriented exploration. Ratings are polarized, review length and rating patterns vary substantially across selected apps, and most reviews are automatically identified as English.

The principal caveats are **non-representative sampling, unequal temporal coverage, and the unvalidated meaningful-feedback heuristic**. 
