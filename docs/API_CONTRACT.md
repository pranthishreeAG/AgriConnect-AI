
# AgriConnect AI – API Contract

## 1. API Information

- Project: AgriConnect AI
- Backend: Python Flask
- API Style: REST API
- Data Format: JSON
- Authentication: Flask session-based authentication
- Database: MySQL (`agriconnect_db`)
- API Base URL: `/api`

All four team members must follow this contract while developing their modules.

## 2. General API Rules

1. All API endpoints must start with `/api`.
2. Use JSON for request and response bodies, except file uploads.
3. Use `snake_case` for JSON keys and database fields.
4. Use HTTP methods according to the operation:
   - GET: Retrieve data.
   - POST: Create data or perform an action.
   - PUT: Update an existing resource.
   - PATCH: Partially update a resource.
   - DELETE: Delete a resource.
5. All protected endpoints require an authenticated session.
6. Role-based access must be checked on the backend.
7. Passwords must never be returned in API responses.
8. Database queries must use parameterized SQL.
9. All errors must follow the common response format.
10. Do not rename agreed endpoints or response fields without team approval.

## 3. Common Response Format

### Success Response

{
  "success": true,
  "message": "Operation completed successfully",
  "data": {}
}

### Error Response

{
  "success": false,
  "message": "An error occurred",
  "data": null
}

### HTTP Status Codes

| Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 400 | Invalid request |
| 401 | Authentication required |
| 403 | Permission denied |
| 404 | Resource not found |
| 409 | Conflict or duplicate operation |
| 500 | Internal server error |

## 4. Authentication APIs

### 4.1 Register User

- Method: POST
- Endpoint: `/api/auth/register`
- Access: Public

Request:

{
  "full_name": "Ravi Kumar",
  "email": "ravi@example.com",
  "phone": "9876543210",
  "password": "example_password",
  "role": "farmer",
  "address": "Village Address",
  "village": "Example Village",
  "district": "Shivamogga",
  "state": "Karnataka",
  "preferred_language": "Kannada"
}

Rules:
- Allowed roles: farmer and buyer for public registration.
- Admin accounts must be created through a controlled administrative process.
- Email must be unique.
- Password must be securely hashed.
- Farmer registration must be free.

### 4.2 Login

- Method: POST
- Endpoint: `/api/auth/login`
- Access: Public

Request:

{
  "email": "ravi@example.com",
  "password": "example_password"
}

Response data:

{
  "user_id": 1,
  "full_name": "Ravi Kumar",
  "email": "ravi@example.com",
  "role": "farmer"
}

A successful login creates a Flask session.

### 4.3 Logout

- Method: POST
- Endpoint: `/api/auth/logout`
- Access: Authenticated users

### 4.4 Get Current User

- Method: GET
- Endpoint: `/api/auth/me`
- Access: Authenticated users

Returns the currently logged-in user's profile and role.

## 5. Product APIs

### 5.1 Create Product Listing

- Method: POST
- Endpoint: `/api/products`
- Access: Farmer

Request:

{
  "crop_name": "Tomato",
  "description": "Fresh tomatoes",
  "quantity": 100,
  "unit": "kg",
  "quality_grade": "A",
  "expected_price": 30,
  "minimum_price": 25,
  "harvest_date": "2026-11-30",
  "location": "Shivamogga"
}

Rules:
- Only farmers can create listings.
- The farmer ID is obtained from the authenticated session.
- Quantity and prices must be valid.
- Expected price must not be lower than minimum price.
- Initial listing status is `open`.

For image uploads, use multipart/form-data with the agreed image field name `image`. The backend stores the file and saves its relative path in `image_path`.

### 5.2 Get All Products

- Method: GET
- Endpoint: `/api/products`
- Access: Public

Optional query parameters:
- `crop_name`
- `district`
- `state`
- `quality_grade`
- `status`

### 5.3 Get Product Details

- Method: GET
- Endpoint: `/api/products/<product_id>`
- Access: Public

Returns product details and available listing information.

### 5.4 Update Product

- Method: PUT
- Endpoint: `/api/products/<product_id>`
- Access: Listing farmer

Only the owner can update a listing. Closed, sold or cancelled listings cannot be edited.

### 5.5 Delete Product

- Method: DELETE
- Endpoint: `/api/products/<product_id>`
- Access: Listing farmer

Only listings without an accepted sale can be cancelled or deleted. Prefer changing the status to `cancelled` instead of physically deleting a listing.

## 6. Bidding APIs

### 6.1 Place Bid

- Method: POST
- Endpoint: `/api/bids`
- Access: Buyer

Request:

{
  "product_id": 1,
  "bid_amount": 35,
  "quantity": 100
}

Rules:
- Only buyers can place bids.
- A buyer cannot bid on their own product.
- Product must have `open` status.
- Bid amount must meet the farmer's minimum price.
- Bid quantity must not exceed available quantity.
- A buyer can maintain one bid record per product.
- Repeated bids from the same buyer update the existing bid.
- Every bid update must create a bid_history record.

### 6.2 Get Product Bids

- Method: GET
- Endpoint: `/api/products/<product_id>/bids`
- Access: Listing farmer

Returns bids for the specified listing.

### 6.3 Get My Bids

- Method: GET
- Endpoint: `/api/bids/my`
- Access: Buyer

Returns bids placed by the logged-in buyer.

### 6.4 Update Bid

- Method: PUT
- Endpoint: `/api/bids/<bid_id>`
- Access: Bid-owning buyer

Request:

{
  "bid_amount": 40,
  "quantity": 100
}

Every change must be recorded in bid_history.

### 6.5 Withdraw Bid

- Method: PATCH
- Endpoint: `/api/bids/<bid_id>/withdraw`
- Access: Bid-owning buyer

### 6.6 Accept Bid

- Method: POST
- Endpoint: `/api/bids/<bid_id>/accept`
- Access: Listing farmer

Rules:
- Only the farmer who owns the listing can accept a bid.
- Product must still be open.
- Bid must be active.
- Only one bid can be accepted for a product.
- Accepted bid status becomes `accepted`.
- Other active bids become `rejected`.
- Product status becomes `closed`.
- A transaction record must be created.
- These operations must execute in one database transaction with appropriate row locking.

Response data:

{
  "transaction_id": 1,
  "product_id": 1,
  "bid_id": 5,
  "status": "confirmed"
}

## 7. Transaction APIs

### 7.1 Get My Transactions

- Method: GET
- Endpoint: `/api/transactions`
- Access: Authenticated users

Returns transactions where the logged-in user is the farmer or buyer.

### 7.2 Get Transaction Details

- Method: GET
- Endpoint: `/api/transactions/<transaction_id>`
- Access: Transaction participants or admin

### 7.3 Update Transaction Status

- Method: PATCH
- Endpoint: `/api/transactions/<transaction_id>/status`
- Access: Authorized transaction participant or admin

Request:

{
  "status": "completed"
}

Only valid status transitions are allowed.

## 8. Wallet APIs

### 8.1 Get Wallet

- Method: GET
- Endpoint: `/api/wallet`
- Access: Buyer

Returns the buyer's wallet balance.

### 8.2 Add Demo Funds

- Method: POST
- Endpoint: `/api/wallet/deposit`
- Access: Buyer

Request:

{
  "amount": 1000
}

Rules:
- This is a simulated hackathon deposit.
- Clearly label the operation as demo funding.
- Record it in wallet_transactions.
- Do not claim that real money was transferred.

### 8.3 Get Wallet History

- Method: GET
- Endpoint: `/api/wallet/history`
- Access: Buyer

### 8.4 Make Payment

- Method: POST
- Endpoint: `/api/wallet/pay`
- Access: Buyer

Request:

{
  "transaction_id": 1
}

Rules:
- Verify the transaction belongs to the buyer.
- Check payment status and wallet balance.
- Do not allow duplicate payments.
- Update wallet balance and create wallet transaction record atomically.
- Mark the sale transaction as paid.
- Use the accepted sale's total amount; do not accept an arbitrary payment amount from the client.

### 8.5 Refund Payment

- Method: POST
- Endpoint: `/api/wallet/refund`
- Access: Authorized backend/admin process

Request:

{
  "transaction_id": 1
}

Only eligible payments can be refunded. Update the wallet and records atomically. Do not allow duplicate refunds.

## 9. Rewards APIs

### 9.1 Get Reward Balance

- Method: GET
- Endpoint: `/api/rewards`
- Access: Authenticated users

Returns total earned points, redeemed points and available points.

### 9.2 Get Reward History

- Method: GET
- Endpoint: `/api/rewards/history`
- Access: Authenticated users

### 9.3 Earn Reward Points

- Method: POST
- Endpoint: `/api/rewards/earn`
- Access: Backend-controlled operation

Request:

{
  "points": 50,
  "reason": "Successful transaction",
  "reference_type": "transaction",
  "reference_id": 1
}

Only authorized backend logic may award points. Prevent duplicate credits for the same eligible activity.

### 9.4 Redeem Reward Points

- Method: POST
- Endpoint: `/api/rewards/redeem`
- Access: Authenticated users

Request:

{
  "points": 100,
  "equipment_id": 1
}

Rules:
- Verify available points.
- Verify equipment eligibility.
- Prevent negative point balances.
- Record redemption in rewards.
- Complete redemption atomically with the related equipment order.

## 10. Equipment Marketplace APIs

### 10.1 Get Equipment

- Method: GET
- Endpoint: `/api/equipment`
- Access: Public

### 10.2 Get Equipment Details

- Method: GET
- Endpoint: `/api/equipment/<equipment_id>`
- Access: Public

### 10.3 Create Equipment Listing

- Method: POST
- Endpoint: `/api/equipment`
- Access: Admin

### 10.4 Place Equipment Order

- Method: POST
- Endpoint: `/api/equipment/orders`
- Access: Authenticated user

Request:

{
  "equipment_id": 1,
  "quantity": 2
}

The backend calculates the applicable discount and final price. Do not trust prices or discounts sent by the frontend.

### 10.5 Get Equipment Orders

- Method: GET
- Endpoint: `/api/equipment/orders`
- Access: Authenticated user

Returns the logged-in user's orders.

## 11. Market Intelligence APIs

### 11.1 Get Market Prices

- Method: GET
- Endpoint: `/api/market/prices`
- Access: Public

Optional query parameters:
- `crop_name`
- `district`
- `state`
- `recorded_date`

### 11.2 Compare Market Prices

- Method: GET
- Endpoint: `/api/market/compare`
- Access: Public

Query parameters:
- `crop_name`
- `state`

Returns available price records for comparison across markets.

### 11.3 Get Market Recommendations

- Method: POST
- Endpoint: `/api/market/recommendations`
- Access: Authenticated users

Request:

{
  "crop_name": "Tomato",
  "district": "Shivamogga",
  "quantity": 100
}

Returns recommendations based on available market price data.

### 11.4 Get Price Trends

- Method: GET
- Endpoint: `/api/market/trends`
- Access: Public

Query parameters:
- `crop_name`
- `market_name`

Returns historical price records for charting and trend analysis.

## 12. AI Assistant APIs

### 12.1 Chat with Assistant

- Method: POST
- Endpoint: `/api/assistant/chat`
- Access: Public or authenticated users

Request:

{
  "message": "What is the current tomato market price?",
  "language": "English"
}

Response data:

{
  "reply": "Here is the available tomato market price information.",
  "language": "English"
}

The assistant may use market price data and platform information to answer questions.

### 12.2 Supported Languages

The initial hackathon prototype may demonstrate English and Kannada. The system should be designed so additional Indian languages can be added.

### 12.3 Voice Interaction

Voice input and speech output may be handled through frontend browser capabilities or an integrated speech service. Voice recordings must not be stored unless explicitly required and consented to.

## 13. Notification APIs

### 13.1 Get Notifications

- Method: GET
- Endpoint: `/api/notifications`
- Access: Authenticated users

Returns notifications belonging to the logged-in user.

### 13.2 Mark Notification as Read

- Method: PATCH
- Endpoint: `/api/notifications/<notification_id>/read`
- Access: Notification owner

## 14. API Ownership and File Responsibilities

| Member | Responsibility | Main Files |
|---|---|---|
| Member 1 | Frontend and UI | templates/, static/ |
| Member 2 | Flask backend and authentication | app.py, config.py, routes/auth.py |
| Member 3 | Database and bidding | database.py, schema.sql, routes/products.py, routes/bidding.py, routes/transactions.py |
| Member 4 | AI and market intelligence | routes/assistant.py, routes/market.py, services/market_service.py |

Shared modules:
- Wallet: routes/wallet.py
- Rewards: routes/rewards.py, services/reward_service.py
- Equipment: equipment endpoints and corresponding frontend pages

Members must coordinate before editing shared files.

## 15. Integration Rules

1. All members must use the same database name: `agriconnect_db`.
2. All members must follow DATABASE_SCHEMA.md.
3. All members must follow this API_CONTRACT.md.
4. Do not independently rename tables, columns or API fields.
5. Backend responses must follow the common JSON format.
6. Frontend code must use the documented API endpoints.
7. Database operations must use the shared database connection module.
8. Authentication and authorization must be verified on the backend.
9. Use Git branches for individual development.
10. Discuss and approve contract changes before implementation.

## 16. Project Scope Notes

- This API contract defines the intended integration interface.
- Not every endpoint needs a complete implementation for the initial hackathon demonstration.
- Demo wallet deposits are simulated.
- Sample market data must be identified as sample data.
- AI predictions must not be presented as guaranteed prices.
- Advanced live updates may initially use periodic frontend polling.

---

**This document and DATABASE_SCHEMA.md are the shared integration references for all four team members.**
