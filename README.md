# Entebbe Youth Marketplace, Gig Services & Rentals Database (`youth_market_db`)

A production-ready relational **MySQL** database powering a hyper-local marketplace for **Entebbe, Uganda**, connecting youth, local shoppers, service providers, and landlords in one unified platform.

## Core Features & Business Logic
* **Unified Multi-Vertical Catalog:** Supports **New & Used Products** (phone accessories, electronics, household gear), **Youth Gig Services** (repairs, graphic design, tutoring, errands), and **Rental Units** (single/double rooms, hostels, shops) using dynamic category dropdowns.
* **Cash on Delivery (COD) with PIN Verification:** Tracks local meetups with a 4-digit delivery PIN and blocks duplicate or unverified reviews.
* **Automated Anti-Fraud Trigger (`trg_track_no_shows`):** Automatically increments a buyer's `no_show_count` whenever a meetup order is marked `CANCELLED_NO_SHOW`.
* **Monetization & Ad Tracking (`ad_campaigns`):** Tracks Mobile Money boosted listings and local business banner ads with impression counters, click counters, and unique transaction references.
* **Performance & DBA Security:** Uses composite indexes (`idx_listings_search`) for fast search filtering and enforces Role-Based Access Control (`market_app_user` restricted to `SELECT`, `INSERT`, and `UPDATE`).

## Database Schema (6 Normalized Tables)
1. `users` – Customer, youth worker, and landlord profiles with verification flags and no-show tracking.
2. `categories` – Dynamic dropdown categories segmented by `PRODUCT`, `GIG_SERVICE`, and `RENTAL`.
3. `listings` – Active marketplace posts linked via Foreign Keys to `users` and `categories`.
4. `orders` – Cash on Delivery order records with meetup locations and 4-digit confirmation PINs.
5. `reviews` – Verified 1-to-5 star seller ratings enforced with `CHECK` constraints.
6. `ad_campaigns` – Revenue ledger for boosted posts and local banner advertiseme
