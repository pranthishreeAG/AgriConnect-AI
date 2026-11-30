
# AgriConnect AI – Database Schema

## 1. Database Information

- Database Name: `agriconnect_db`
- Database Engine: MySQL 8.0+
- Character Set: utf8mb4
- Backend: Python Flask
- Database Connector: PyMySQL

This database supports the AgriConnect AI agricultural marketplace, including farmer and buyer accounts, crop listings, competitive bidding, transactions, buyer wallets, reward points, agricultural equipment and market intelligence.

## 2. Tables Overview

| Table | Description |
|---|---|
| users | Stores farmer, buyer and admin accounts |
| products | Stores agricultural product listings |
| bids | Stores buyer bids on products |
| transactions | Stores accepted bids and sales |
| wallets | Stores buyer wallet balances |
| wallet_transactions | Stores wallet financial activities |
| rewards | Stores earned and redeemed loyalty points |
| equipment | Stores agricultural equipment listings |
| equipment_orders | Stores equipment purchase records |
| market_prices | Stores crop prices across markets |
| notifications | Stores notifications for users |
| bid_history | Stores changes made to bids |

## 3. Table Definitions

### 3.1 users

Stores all registered platform users.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| user_id | INT | PK, AUTO_INCREMENT | Unique user ID |
| full_name | VARCHAR(100) | NOT NULL | User's name |
| email | VARCHAR(150) | UNIQUE, NOT NULL | Login email |
| phone | VARCHAR(20) | UNIQUE | Phone number |
| password_hash | VARCHAR(255) | NOT NULL | Hashed password |
| role | ENUM | NOT NULL | farmer, buyer, admin |
| address | VARCHAR(255) | NULL | Address |
| village | VARCHAR(100) | NULL | Village |
| district | VARCHAR(100) | NULL | District |
| state | VARCHAR(100) | NULL | State |
| preferred_language | VARCHAR(30) | DEFAULT 'English' | Preferred language |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Registration date |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Last update |

### 3.2 products

Stores agricultural produce listed by farmers.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| product_id | INT | PK, AUTO_INCREMENT | Product ID |
| farmer_id | INT | FK → users.user_id | Listing farmer |
| crop_name | VARCHAR(100) | NOT NULL | Crop name |
| description | TEXT | NULL | Product description |
| quantity | DECIMAL(12,2) | NOT NULL | Available quantity |
| unit | VARCHAR(20) | NOT NULL | kg, quintal, tonne, etc. |
| quality_grade | VARCHAR(50) | NULL | Produce quality |
| expected_price | DECIMAL(12,2) | NOT NULL | Expected price per unit |
| minimum_price | DECIMAL(12,2) | NOT NULL | Minimum acceptable price per unit |
| harvest_date | DATE | NULL | Harvest date |
| location | VARCHAR(255) | NULL | Produce location |
| image_path | VARCHAR(255) | NULL | Uploaded image path |
| status | ENUM | DEFAULT 'open' | open, closed, sold, cancelled |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Listing date |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Last update |

### 3.3 bids

Stores buyers' bids on agricultural listings.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| bid_id | INT | PK, AUTO_INCREMENT | Bid ID |
| product_id | INT | FK → products.product_id | Listed product |
| buyer_id | INT | FK → users.user_id | Bidding buyer |
| bid_amount | DECIMAL(12,2) | NOT NULL | Price per unit |
| quantity | DECIMAL(12,2) | NOT NULL | Quantity requested |
| status | ENUM | DEFAULT 'active' | active, accepted, rejected, withdrawn, outbid |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Initial bid time |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Last bid update |

**Unique constraint:** One bid record per buyer per product (`product_id`, `buyer_id`). Updates to a bid are recorded in `bid_history`.

### 3.4 transactions

Stores accepted bids and agricultural sales.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| transaction_id | INT | PK, AUTO_INCREMENT | Transaction ID |
| product_id | INT | FK → products.product_id, UNIQUE | Sold product |
| bid_id | INT | FK → bids.bid_id, UNIQUE | Accepted bid |
| farmer_id | INT | FK → users.user_id | Seller |
| buyer_id | INT | FK → users.user_id | Buyer |
| quantity | DECIMAL(12,2) | NOT NULL | Agreed quantity |
| price_per_unit | DECIMAL(12,2) | NOT NULL | Accepted price |
| total_amount | DECIMAL(14,2) | NOT NULL | Total sale value |
| payment_status | ENUM | DEFAULT 'pending' | pending, paid, refunded |
| status | ENUM | DEFAULT 'confirmed' | confirmed, processing, completed, cancelled |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Transaction date |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Last update |

### 3.5 wallets

Stores buyer wallet balances.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| wallet_id | INT | PK, AUTO_INCREMENT | Wallet ID |
| buyer_id | INT | FK → users.user_id, UNIQUE | Wallet owner |
| balance | DECIMAL(14,2) | DEFAULT 0.00 | Available balance |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Last update |

Only buyers can have wallets. Wallet funding and payments must be recorded in `wallet_transactions`.

### 3.6 wallet_transactions

Stores all wallet activities.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| wallet_transaction_id | INT | PK, AUTO_INCREMENT | Wallet transaction ID |
| wallet_id | INT | FK → wallets.wallet_id | Related wallet |
| transaction_id | INT | FK → transactions.transaction_id, NULL | Related crop sale |
| amount | DECIMAL(14,2) | NOT NULL | Transaction amount |
| transaction_type | ENUM | NOT NULL | deposit, payment, refund |
| status | ENUM | DEFAULT 'pending' | pending, successful, failed |
| reference_number | VARCHAR(100) | UNIQUE, NULL | Payment reference |
| description | VARCHAR(255) | NULL | Activity description |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Activity date |

### 3.7 rewards

Stores loyalty point activities.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| reward_id | INT | PK, AUTO_INCREMENT | Reward record ID |
| user_id | INT | FK → users.user_id | User receiving points |
| points | INT | NOT NULL | Number of points |
| entry_type | ENUM | NOT NULL | earned, redeemed |
| reason | VARCHAR(255) | NOT NULL | Reason for points |
| reference_type | VARCHAR(50) | NULL | Related activity type |
| reference_id | INT | NULL | Related record ID |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Activity date |

Available reward points are calculated as earned points minus redeemed points. The backend must prevent negative balances and duplicate reward credits.

### 3.8 equipment

Stores agricultural tools and equipment available for purchase.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| equipment_id | INT | PK, AUTO_INCREMENT | Equipment ID |
| name | VARCHAR(150) | NOT NULL | Equipment name |
| description | TEXT | NULL | Product details |
| category | VARCHAR(100) | NULL | Equipment category |
| price | DECIMAL(12,2) | NOT NULL | Original price |
| stock_quantity | INT | DEFAULT 0 | Available stock |
| image_path | VARCHAR(255) | NULL | Equipment image |
| sponsor_name | VARCHAR(150) | NULL | Sponsoring company |
| discount_percent | DECIMAL(5,2) | DEFAULT 0.00 | Sponsored discount |
| points_required | INT | DEFAULT 0 | Points required for redemption |
| status | ENUM | DEFAULT 'available' | available, unavailable |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Listing date |

### 3.9 equipment_orders

Stores equipment marketplace purchases.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| equipment_order_id | INT | PK, AUTO_INCREMENT | Order ID |
| buyer_id | INT | FK → users.user_id | Purchasing user |
| equipment_id | INT | FK → equipment.equipment_id | Equipment purchased |
| quantity | INT | NOT NULL | Quantity ordered |
| unit_price | DECIMAL(12,2) | NOT NULL | Price per item at purchase |
| discount_amount | DECIMAL(12,2) | DEFAULT 0.00 | Discount applied |
| total_amount | DECIMAL(14,2) | NOT NULL | Final amount |
| status | ENUM | DEFAULT 'pending' | pending, confirmed, shipped, delivered, cancelled |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Order date |

### 3.10 market_prices

Stores agricultural market price information.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| market_price_id | INT | PK, AUTO_INCREMENT | Record ID |
| crop_name | VARCHAR(100) | NOT NULL | Crop name |
| market_name | VARCHAR(150) | NOT NULL | Market name |
| district | VARCHAR(100) | NULL | District |
| state | VARCHAR(100) | NULL | State |
| min_price | DECIMAL(12,2) | NULL | Minimum price |
| max_price | DECIMAL(12,2) | NULL | Maximum price |
| modal_price | DECIMAL(12,2) | NULL | Modal price |
| price_unit | VARCHAR(20) | DEFAULT 'quintal' | Price unit |
| recorded_date | DATE | NOT NULL | Price record date |
| source | VARCHAR(255) | NULL | Dataset or source name |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Record insertion date |

Market price records should retain their source and recorded date. Sample or dummy data must be clearly identified.

### 3.11 notifications

Stores user notifications.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| notification_id | INT | PK, AUTO_INCREMENT | Notification ID |
| user_id | INT | FK → users.user_id | Recipient |
| title | VARCHAR(150) | NOT NULL | Notification title |
| message | TEXT | NOT NULL | Notification message |
| notification_type | VARCHAR(50) | NULL | Notification category |
| is_read | BOOLEAN | DEFAULT FALSE | Read status |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Notification date |

### 3.12 bid_history

Stores bid changes for transparency.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| history_id | INT | PK, AUTO_INCREMENT | History ID |
| bid_id | INT | FK → bids.bid_id | Related bid |
| old_amount | DECIMAL(12,2) | NULL | Previous bid amount |
| new_amount | DECIMAL(12,2) | NOT NULL | New bid amount |
| old_quantity | DECIMAL(12,2) | NULL | Previous quantity |
| new_quantity | DECIMAL(12,2) | NOT NULL | New quantity |
| changed_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Change date |

## 4. Main Relationships

1. One user can create multiple agricultural product listings.
2. One product can receive bids from multiple buyers.
3. One buyer can bid on multiple products.
4. Each product can have at most one accepted bid and one sale transaction.
5. Each buyer has at most one wallet.
6. One wallet can have multiple wallet transactions.
7. One user can have multiple reward records.
8. One equipment item can appear in multiple equipment orders.
9. One user can receive multiple notifications.
10. One bid can have multiple history records.

## 5. Important Business Rules

- Farmers and buyers register through the same users table with different roles.
- Passwords must be stored as secure hashes, never as plain text.
- Only farmers can create and manage their own crop listings.
- Only buyers can place or update bids.
- Buyers cannot bid on their own products.
- Bid amount must be greater than zero and meet the farmer's minimum price.
- Bid quantity must not exceed the available product quantity.
- A bid update must create a bid_history record.
- A product must have only one accepted bid.
- Accepting a bid must close the listing and create a transaction.
- All related bid and product changes must be performed in a database transaction.
- Farmers can use the platform without paying registration or listing fees.
- Buyer wallet funding is optional until a payment is initiated.
- Wallet deposits, payments and refunds must be recorded.
- Reward point earning and redemption must be recorded in the rewards table.
- Equipment orders must preserve the price and discount applied at purchase time.
- Market price records must retain their source and date.
- Use database transactions for wallet balance changes and bid acceptance to prevent inconsistent records.

## 6. Database Security

- Use parameterized SQL queries.
- Hash passwords using Werkzeug or another secure password hashing method.
- Validate all user inputs on the backend.
- Use foreign keys to maintain relationships.
- Restrict access according to user roles.
- Do not store payment card details or passwords in plain text.
- Store database credentials in environment variables.

## 7. Integration Rule

All four project members must use this database schema as the single source of truth.

Members must not independently rename tables, columns, primary keys or foreign keys. Any proposed database change must be discussed and agreed upon by the team before implementation.
