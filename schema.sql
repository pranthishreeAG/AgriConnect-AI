
-- =====================================================
-- AgriConnect AI
-- Common MySQL Database Schema
-- MySQL 8.0+
-- =====================================================

CREATE DATABASE IF NOT EXISTS agriconnect_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE agriconnect_db;

-- =====================================================
-- 1. USERS
-- =====================================================

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(20) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,

    role ENUM('farmer', 'buyer', 'admin') NOT NULL,

    address VARCHAR(255),
    village VARCHAR(100),
    district VARCHAR(100),
    state VARCHAR(100),

    preferred_language VARCHAR(30) DEFAULT 'English',

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- =====================================================
-- 2. PRODUCTS
-- =====================================================

CREATE TABLE IF NOT EXISTS products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,

    farmer_id INT NOT NULL,

    crop_name VARCHAR(100) NOT NULL,
    description TEXT,

    quantity DECIMAL(12,2) NOT NULL,
    unit VARCHAR(20) NOT NULL,

    quality_grade VARCHAR(50),

    expected_price DECIMAL(12,2) NOT NULL,
    minimum_price DECIMAL(12,2) NOT NULL,

    harvest_date DATE,
    location VARCHAR(255),
    image_path VARCHAR(255),

    status ENUM(
        'open',
        'closed',
        'sold',
        'cancelled'
    ) DEFAULT 'open',

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_products_farmer
        FOREIGN KEY (farmer_id)
        REFERENCES users(user_id),

    CONSTRAINT chk_product_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_product_prices
        CHECK (
            expected_price > 0
            AND minimum_price > 0
            AND expected_price >= minimum_price
        ),

    INDEX idx_products_farmer (farmer_id),
    INDEX idx_products_crop (crop_name),
    INDEX idx_products_status (status)
) ENGINE=InnoDB;

-- =====================================================
-- 3. BIDS
-- =====================================================

CREATE TABLE IF NOT EXISTS bids (
    bid_id INT AUTO_INCREMENT PRIMARY KEY,

    product_id INT NOT NULL,
    buyer_id INT NOT NULL,

    bid_amount DECIMAL(12,2) NOT NULL,
    quantity DECIMAL(12,2) NOT NULL,

    status ENUM(
        'active',
        'accepted',
        'rejected',
        'withdrawn',
        'outbid'
    ) DEFAULT 'active',

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_bids_product
        FOREIGN KEY (product_id)
        REFERENCES products(product_id),

    CONSTRAINT fk_bids_buyer
        FOREIGN KEY (buyer_id)
        REFERENCES users(user_id),

    CONSTRAINT uq_buyer_product
        UNIQUE (product_id, buyer_id),

    CONSTRAINT chk_bid_amount
        CHECK (bid_amount > 0),

    CONSTRAINT chk_bid_quantity
        CHECK (quantity > 0),

    INDEX idx_bids_product (product_id),
    INDEX idx_bids_buyer (buyer_id),
    INDEX idx_bids_status (status)
) ENGINE=InnoDB;

-- =====================================================
-- 4. TRANSACTIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,

    product_id INT NOT NULL UNIQUE,
    bid_id INT NOT NULL UNIQUE,

    farmer_id INT NOT NULL,
    buyer_id INT NOT NULL,

    quantity DECIMAL(12,2) NOT NULL,
    price_per_unit DECIMAL(12,2) NOT NULL,
    total_amount DECIMAL(14,2) NOT NULL,

    payment_status ENUM(
        'pending',
        'paid',
        'refunded'
    ) DEFAULT 'pending',

    status ENUM(
        'confirmed',
        'processing',
        'completed',
        'cancelled'
    ) DEFAULT 'confirmed',

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_transactions_product
        FOREIGN KEY (product_id)
        REFERENCES products(product_id),

    CONSTRAINT fk_transactions_bid
        FOREIGN KEY (bid_id)
        REFERENCES bids(bid_id),

    CONSTRAINT fk_transactions_farmer
        FOREIGN KEY (farmer_id)
        REFERENCES users(user_id),

    CONSTRAINT fk_transactions_buyer
        FOREIGN KEY (buyer_id)
        REFERENCES users(user_id),

    CONSTRAINT chk_transaction_values
        CHECK (
            quantity > 0
            AND price_per_unit > 0
            AND total_amount > 0
        ),

    INDEX idx_transactions_farmer (farmer_id),
    INDEX idx_transactions_buyer (buyer_id)
) ENGINE=InnoDB;

-- =====================================================
-- 5. WALLETS
-- =====================================================

CREATE TABLE IF NOT EXISTS wallets (
    wallet_id INT AUTO_INCREMENT PRIMARY KEY,

    buyer_id INT NOT NULL UNIQUE,

    balance DECIMAL(14,2) DEFAULT 0.00,

    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_wallets_buyer
        FOREIGN KEY (buyer_id)
        REFERENCES users(user_id),

    CONSTRAINT chk_wallet_balance
        CHECK (balance >= 0)
) ENGINE=InnoDB;

-- =====================================================
-- 6. WALLET TRANSACTIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS wallet_transactions (
    wallet_transaction_id INT AUTO_INCREMENT PRIMARY KEY,

    wallet_id INT NOT NULL,
    transaction_id INT NULL,

    amount DECIMAL(14,2) NOT NULL,

    transaction_type ENUM(
        'deposit',
        'payment',
        'refund'
    ) NOT NULL,

    status ENUM(
        'pending',
        'successful',
        'failed'
    ) DEFAULT 'pending',

    reference_number VARCHAR(100) UNIQUE,
    description VARCHAR(255),

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_wallet_transactions_wallet
        FOREIGN KEY (wallet_id)
        REFERENCES wallets(wallet_id),

    CONSTRAINT fk_wallet_transactions_sale
        FOREIGN KEY (transaction_id)
        REFERENCES transactions(transaction_id),

    CONSTRAINT chk_wallet_transaction_amount
        CHECK (amount > 0),

    INDEX idx_wallet_transactions_wallet (wallet_id)
) ENGINE=InnoDB;

-- =====================================================
-- 7. REWARDS
-- =====================================================

CREATE TABLE IF NOT EXISTS rewards (
    reward_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    points INT NOT NULL,

    entry_type ENUM(
        'earned',
        'redeemed'
    ) NOT NULL,

    reason VARCHAR(255) NOT NULL,

    reference_type VARCHAR(50),
    reference_id INT,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_rewards_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id),

    CONSTRAINT chk_reward_points
        CHECK (points > 0),

    INDEX idx_rewards_user (user_id)
) ENGINE=InnoDB;

-- =====================================================
-- 8. EQUIPMENT
-- =====================================================

CREATE TABLE IF NOT EXISTS equipment (
    equipment_id INT AUTO_INCREMENT PRIMARY KEY,

    name VARCHAR(150) NOT NULL,
    description TEXT,
    category VARCHAR(100),

    price DECIMAL(12,2) NOT NULL,
    stock_quantity INT DEFAULT 0,

    image_path VARCHAR(255),

    sponsor_name VARCHAR(150),
    discount_percent DECIMAL(5,2) DEFAULT 0.00,
    points_required INT DEFAULT 0,

    status ENUM(
        'available',
        'unavailable'
    ) DEFAULT 'available',

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_equipment_price
        CHECK (price >= 0),

    CONSTRAINT chk_equipment_stock
        CHECK (stock_quantity >= 0),

    CONSTRAINT chk_equipment_discount
        CHECK (discount_percent >= 0 AND discount_percent <= 100),

    CONSTRAINT chk_equipment_points
        CHECK (points_required >= 0)
) ENGINE=InnoDB;

-- =====================================================
-- 9. EQUIPMENT ORDERS
-- =====================================================

CREATE TABLE IF NOT EXISTS equipment_orders (
    equipment_order_id INT AUTO_INCREMENT PRIMARY KEY,

    buyer_id INT NOT NULL,
    equipment_id INT NOT NULL,

    quantity INT NOT NULL,

    unit_price DECIMAL(12,2) NOT NULL,
    discount_amount DECIMAL(12,2) DEFAULT 0.00,
    total_amount DECIMAL(14,2) NOT NULL,

    status ENUM(
        'pending',
        'confirmed',
        'shipped',
        'delivered',
        'cancelled'
    ) DEFAULT 'pending',

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_equipment_orders_buyer
        FOREIGN KEY (buyer_id)
        REFERENCES users(user_id),

    CONSTRAINT fk_equipment_orders_item
        FOREIGN KEY (equipment_id)
        REFERENCES equipment(equipment_id),

    CONSTRAINT chk_equipment_order_values
        CHECK (
            quantity > 0
            AND unit_price >= 0
            AND discount_amount >= 0
            AND total_amount >= 0
        ),

    INDEX idx_equipment_orders_buyer (buyer_id)
) ENGINE=InnoDB;

-- =====================================================
-- 10. MARKET PRICES
-- =====================================================

CREATE TABLE IF NOT EXISTS market_prices (
    market_price_id INT AUTO_INCREMENT PRIMARY KEY,

    crop_name VARCHAR(100) NOT NULL,
    market_name VARCHAR(150) NOT NULL,

    district VARCHAR(100),
    state VARCHAR(100),

    min_price DECIMAL(12,2),
    max_price DECIMAL(12,2),
    modal_price DECIMAL(12,2),

    price_unit VARCHAR(20) DEFAULT 'quintal',

    recorded_date DATE NOT NULL,

    source VARCHAR(255),

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_market_prices
        CHECK (
            (min_price IS NULL OR min_price >= 0)
            AND (max_price IS NULL OR max_price >= 0)
            AND (modal_price IS NULL OR modal_price >= 0)
        ),

    INDEX idx_market_crop (crop_name),
    INDEX idx_market_location (state, district),
    INDEX idx_market_date (recorded_date)
) ENGINE=InnoDB;

-- =====================================================
-- 11. NOTIFICATIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,

    notification_type VARCHAR(50),

    is_read BOOLEAN DEFAULT FALSE,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_notifications_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id),

    INDEX idx_notifications_user (user_id)
) ENGINE=InnoDB;

-- =====================================================
-- 12. BID HISTORY
-- =====================================================

CREATE TABLE IF NOT EXISTS bid_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,

    bid_id INT NOT NULL,

    old_amount DECIMAL(12,2),
    new_amount DECIMAL(12,2) NOT NULL,

    old_quantity DECIMAL(12,2),
    new_quantity DECIMAL(12,2) NOT NULL,

    changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_bid_history_bid
        FOREIGN KEY (bid_id)
        REFERENCES bids(bid_id),

    INDEX idx_bid_history_bid (bid_id)
) ENGINE=InnoDB;

-- =====================================================
-- DATABASE CREATION COMPLETE
-- =====================================================
