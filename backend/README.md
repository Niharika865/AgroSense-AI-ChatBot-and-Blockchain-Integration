## Agro REST API

Base URL: `/api/`

### Farmer register
- Method: POST
- URL: `/api/farmers/register`
- Request JSON:
```json
{
  "name": "Sanjay",
  "email": "sanjay@example.com",
  "phone": "9999999999",
  "password": "secret123"
}
```
- Success Response (201):
```json
{
  "id": 1,
  "name": "Sanjay",
  "email": "sanjay@example.com",
  "phone": "9999999999",
  "verified": false,
  "token": "TOKEN_STRING",
  "user_type": "farmer"
}
```

### Farmer login
- Method: POST
- URL: `/api/farmers/login`
- Request JSON:
```json
{
  "email": "sanjay@example.com",
  "password": "secret123"
}
```
- Success Response (200):
```json
{
  "id": 1,
  "name": "Sanjay",
  "email": "sanjay@example.com",
  "phone": "9999999999",
  "verified": false,
  "token": "TOKEN_STRING",
  "user_type": "farmer"
}
```

### Buyer register
- Method: POST
- URL: `/api/buyers/register`
- Request JSON:
```json
{
  "name": "Riya",
  "email": "riya@example.com",
  "phone": "8888888888",
  "password": "secret123"
}
```
- Success Response (201):
```json
{
  "id": 1,
  "name": "Riya",
  "email": "riya@example.com",
  "phone": "8888888888",
  "verified": false,
  "token": "TOKEN_STRING",
  "user_type": "buyer"
}
```

### Buyer login
- Method: POST
- URL: `/api/buyers/login`
- Request JSON:
```json
{
  "email": "riya@example.com",
  "password": "secret123"
}
```
- Success Response (200):
```json
{
  "id": 1,
  "name": "Riya",
  "email": "riya@example.com",
  "phone": "8888888888",
  "verified": false,
  "token": "TOKEN_STRING",
  "user_type": "buyer"
}
```

### Verified Farmer Profile
- Method: POST (create/update) or GET (view)
- URL: `/api/farmers/verified`
- Auth: required (farmer only)
- Request JSON (POST):
```json
{
  "farm_location": "123 Farm Road, Village, State",
  "farm_gps_latitude": "28.6139",
  "farm_gps_longitude": "77.2090",
  "land_area": "50.00",
  "soil_type": "Loamy",
  "crops_grown": "Wheat, Rice, Corn"
}
```
- Success Response (200):
```json
{
  "id": 1,
  "name": "Sanjay",
  "email": "sanjay@example.com",
  "phone": "9999999999",
  "verified": true,
  "farm_location": "123 Farm Road, Village, State",
  "farm_gps_latitude": "28.6139",
  "farm_gps_longitude": "77.2090",
  "land_area": "50.00",
  "soil_type": "Loamy",
  "crops_grown": "Wheat, Rice, Corn",
  "created_at": "2025-01-01T12:00:00Z",
  "updated_at": "2025-01-01T13:00:00Z"
}
```
- Notes:
  - All fields are optional. Profile is marked as `verified: true` when submitted.
  - Profile data is stored off-chain (in database) for privacy.
  - Only the authenticated farmer can view/update their own profile.

### Verified Buyer Profile
- Method: POST (create/update) or GET (view)
- URL: `/api/buyers/verified`
- Auth: required (buyer only)
- Request JSON (POST):
```json
{
  "business_name": "Green Market Ltd",
  "business_type": "Retailer",
  "location": "456 Business Street, City, State",
  "business_description": "We are a retail chain specializing in organic produce"
}
```
- Success Response (200):
```json
{
  "id": 1,
  "name": "Riya",
  "email": "riya@example.com",
  "phone": "8888888888",
  "verified": true,
  "business_name": "Green Market Ltd",
  "business_type": "Retailer",
  "location": "456 Business Street, City, State",
  "business_description": "We are a retail chain specializing in organic produce",
  "created_at": "2025-01-01T12:00:00Z",
  "updated_at": "2025-01-01T13:00:00Z"
}
```
- Notes:
  - All fields are optional. Profile is marked as `verified: true` when submitted.
  - Profile data is stored off-chain (in database) for privacy.
  - Only the authenticated buyer can view/update their own profile.

### Community (social feed)

Authorization header for protected endpoints:

```
Authorization: Token TOKEN_STRING
```

#### Create post
- Method: POST
- URL: `/api/community/posts`
- Auth: required (Farmer or Buyer)
- Request JSON:
```json
{
  "content": "Sowing wheat today! Any tips for irrigation?",
  "image_url": "https://example.com/image.jpg"
}
```
- Success Response (201, simplified):
```json
{
  "id": 10,
  "content": "Sowing wheat today! Any tips for irrigation?",
  "image_url": "https://example.com/image.jpg",
  "author_type": "farmer",
  "author_id": 1,
  "created_at": "2025-01-01T12:00:00Z",
  "like_count": 0,
  "comments": []
}
```

#### Community feed (public)
- Method: GET
- URL: `/api/community/feed`
- Response (200, array of posts with counts and comments):
```json
[
  {
    "id": 10,
    "content": "Sowing wheat today! Any tips for irrigation?",
    "image_url": "https://example.com/image.jpg",
    "author_type": "farmer",
    "author_id": 1,
    "created_at": "2025-01-01T12:00:00Z",
    "like_count": 2,
    "comments": [
      {
        "id": 5,
        "content": "Use drip if possible.",
        "author_type": "buyer",
        "author_id": 3,
        "created_at": "2025-01-01T12:30:00Z",
        "parent_comment": null,
        "replies": [
          {
            "id": 6,
            "content": "Thanks!",
            "author_type": "farmer",
            "author_id": 1,
            "created_at": "2025-01-01T12:45:00Z"
          }
        ]
      }
    ]
  }
]
```

#### Like a post
- Method: POST
- URL: `/api/community/posts/{post_id}/like`
- Auth: required
- Response:
```json
{ "status": "liked" }
```

#### Unlike a post
- Method: POST
- URL: `/api/community/posts/{post_id}/unlike`
- Auth: required
- Response:
```json
{ "status": "unliked" }
```

#### Comment on a post
- Method: POST
- URL: `/api/community/posts/{post_id}/comments`
- Auth: required
- Request JSON:
```json
{
  "content": "Great update!",
  "parent_comment_id": 5
}
```
- Notes:
  - `parent_comment_id` is optional. Omit it to create a top-level comment; include to create a reply.
- Response (201):
```json
{
  "id": 11,
  "content": "Great update!",
  "author_type": "buyer",
  "author_id": 3,
  "created_at": "2025-01-01T13:00:00Z",
  "parent_comment": 5
}
```

## Marketplace (Batches, Offers, Blockchain)

All blockchain interactions are stubbed for now but return real-looking data and links against Amoy Polygonscan. Contract: `0x92b8cD557046e14aa1c50952761241D13d08855E`.

Use token auth:

```
Authorization: Token TOKEN_STRING
```

### Create Batch
- Method: POST
- URL: `/api/batches/create/`
- Auth: required
- Request JSON:
```json
{
  "crop_name": "Wheat",
  "details": "High quality durum wheat",
  "quantity_kg": "1000.000",
  "price_per_kg": "12.50",
  "image_url": "https://example.com/wheat.jpg",
  "doc_url": "https://example.com/spec.pdf"
}
```
- Response (201):
```json
{
  "id": 1,
  "crop_name": "Wheat",
  "details": "High quality durum wheat",
  "quantity_kg": "1000.000",
  "price_per_kg": "12.50",
  "image_url": "https://example.com/wheat.jpg",
  "doc_url": "https://example.com/spec.pdf",
  "is_sold": false,
  "contract_address": "0x92b8cD557046e14aa1c50952761241D13d08855E",
  "create_tx_hash": "0xcreate000001abc1234567890",
  "qr_code_url": "/media/batch_1_qr.png",
  "polygonscan_url": "https://amoy.polygonscan.com/tx/0xcreate000001abc1234567890",
  "created_at": "2025-01-01T12:00:00Z",
  "tx_hash": "0xcreate000001abc1234567890"
}
```
Notes:
- On-chain price is set to 0 (record-only). The `price_per_kg` shown here is off-chain for display.

### List Active Batches
- Method: GET
- URL: `/api/batches/`
- Response (200):
```json
[
  {
    "id": 1,
    "crop_name": "Wheat",
    "details": "High quality durum wheat",
    "quantity_kg": "1000.000",
    "price_per_kg": "12.50",
    "image_url": "https://example.com/wheat.jpg",
    "doc_url": "https://example.com/spec.pdf",
    "is_sold": false,
    "contract_address": "0x92b8cD557046e14aa1c50952761241D13d08855E",
    "create_tx_hash": "0xcreate000001abc1234567890",
    "qr_code_url": "/media/batch_1_qr.png",
    "polygonscan_url": "https://amoy.polygonscan.com/tx/0xcreate000001abc1234567890",
    "created_at": "2025-01-01T12:00:00Z"
  }
]
```

### Retrieve Batch
- Method: GET
- URL: `/api/batches/{batch_id}/`
- Response (200):
```json
{
  "id": 1,
  "crop_name": "Wheat",
  "details": "High quality durum wheat",
  "quantity_kg": "1000.000",
  "price_per_kg": "12.50",
  "image_url": "https://example.com/wheat.jpg",
  "doc_url": "https://example.com/spec.pdf",
  "is_sold": false,
  "contract_address": "0x92b8cD557046e14aa1c50952761241D13d08855E",
  "create_tx_hash": "0xcreate000001abc1234567890",
  "qr_code_url": "/media/batch_1_qr.png",
  "polygonscan_url": "https://amoy.polygonscan.com/tx/0xcreate000001abc1234567890",
  "created_at": "2025-01-01T12:00:00Z",
  "on_chain": {
    "batch_id": 1,
    "contract_address": "0x92b8cD557046e14aa1c50952761241D13d08855E",
    "owner": "farmer_wallet_address_stub",
    "created_at": "2025-01-01T12:00:00Z",
    "last_price": "12.50",
    "active": true
  }
}
```

### Create Offer
- Method: POST
- URL: `/api/offers/create/`
- Auth: required
- Request JSON:
```json
{
  "batch_id": 1,
  "offered_price": "12.00"
}
```
- Response (201):
```json
{
  "id": 3,
  "batch": 1,
  "buyer_id": 5,
  "offered_price": "12.00",
  "is_accepted": false,
  "accept_tx_hash": "",
  "created_at": "2025-01-01T12:30:00Z"
}
```

### List Offers for a Batch
- Method: GET
- URL: `/api/offers/{batch_id}/`
- Response (200):
```json
[
  {
    "id": 3,
    "batch": 1,
    "buyer_id": 5,
    "offered_price": "12.00",
    "is_accepted": false,
    "accept_tx_hash": "",
    "created_at": "2025-01-01T12:30:00Z"
  }
]
```

### Accept Offer (record sale on-chain)
- Method: POST
- URL: `/api/offers/{offer_id}/accept/`
- Auth: required
- Response (200):
```json
{
  "tx_hash": "0xREAL_HASH_FROM_CHAIN",
  "polygonscan_url": "https://amoy.polygonscan.com/tx/0xREAL_HASH_FROM_CHAIN"
}
```
Notes:
- The on-chain `buyBatch` call is sent with 0 value. This records the acceptance without transferring funds. Gas fees still apply to the signer.

### Purchase (fake payment, finalize sale)

#### Initiate purchase
- Method: POST
- URL: `/api/purchase/initiate/`
- Auth: Buyer only
- Request JSON:
```json
{ "offer_id": 3 }
```
- Response (200):
```json
{ "purchase_id": 9, "payment_session": "SESSION-abc123ff00ddaa55", "amount": "12.00" }
```
- Rules:
  - Offer must be accepted.
  - Only the buyer who owns the offer can initiate.
  - Only one confirmed purchase allowed per offer.

#### Confirm purchase
- Method: POST
- URL: `/api/purchase/confirm/`
- Auth: Buyer only
- Request JSON:
```json
{
  "purchase_id": 9,
  "card_number": "4111111111111111",
  "cvv": "123",
  "expiry_month": 12,
  "expiry_year": 2030
}
```
- Response (200):
```json
{
  "status": "paid",
  "purchase_id": 9,
  "card_last4": "1111",
  "payment_ref": "SESSION-abc123ff00ddaa55"
}
```
- Effect:
  - Sets `batch.is_sold = true`.
  - Records masked card last4 and a fake payment reference.

### Reviews

#### Post review (buyers who completed purchase)
- Method: POST
- URL: `/api/reviews/post/`
- Auth: Buyer only
- Request JSON:
```json
{ "batch_id": 1, "rating": 5, "comment": "Great quality!" }
```
- Response (201):
```json
{
  "id": 4,
  "batch_id": 1,
  "farmer_id": 2,
  "buyer_id": 5,
  "rating": 5,
  "comment": "Great quality!",
  "created_at": "2025-01-01T13:45:00Z"
}
```
- Rules:
  - Only buyers with a confirmed purchase for that batch can review.

#### List reviews for a farmer
- Method: GET
- URL: `/api/reviews/farmer/{farmer_id}/`
- Response (200):
```json
[
  {
    "id": 4,
    "batch_id": 1,
    "farmer_id": 2,
    "buyer_id": 5,
    "rating": 5,
    "comment": "Great quality!",
    "created_at": "2025-01-01T13:45:00Z"
  }
]
```

### Get Blockchain Transaction Info
- Method: GET
- URL: `/api/blockchain/tx/{tx_hash}/`
- Response (200):
```json
{
  "tx_hash": "0xabc123...",
  "status": "success",
  "blockNumber": 12345678,
  "polygonscan_url": "https://amoy.polygonscan.com/tx/0xabc123..."
}
```


### Public QR Scan
- Method: GET
- URL: `/api/public/batch/{batch_id}/`
- Response (200):
```json
{
  "batch": {
    "id": 1,
    "crop_name": "Wheat",
    "details": "High quality durum wheat",
    "quantity_kg": "1000.000",
    "price_per_kg": "12.50",
    "image_url": "https://example.com/wheat.jpg",
    "doc_url": "https://example.com/spec.pdf",
    "is_sold": false,
    "contract_address": "0x92b8cD557046e14aa1c50952761241D13d08855E",
    "create_tx_hash": "0xcreate000001abc1234567890",
    "qr_code_url": "/media/batch_1_qr.png",
    "polygonscan_url": "https://amoy.polygonscan.com/tx/0xcreate000001abc1234567890",
    "created_at": "2025-01-01T12:00:00Z"
  },
  "farmer": {
    "id": 1,
    "name": "Demo Farmer",
    "email": "farmer@example.com"
  },
  "blockchain_proof": {
    "tx_hash": "0xcreate000001abc1234567890",
    "polygonscan_url": "https://amoy.polygonscan.com/tx/0xcreate000001abc1234567890",
    "created_at": "2025-01-01T12:00:00Z",
    "last_price": "12.50"
  }
}
```




