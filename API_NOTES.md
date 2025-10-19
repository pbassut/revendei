# MercadoLibre API Notes

## Authentication

The script uses OAuth 2.0 with Bearer token authentication:
```bash
Authorization: Bearer APP_USR-{app_id}-{timestamp}-{hash}-{user_id}
```

## Working Endpoints

✅ **User Information**
```bash
GET /users/{user_id}
```

✅ **User Items Search**
```bash
GET /users/{user_id}/items/search
```
- Returns list of user's item IDs
- Works for duplicate detection
- Can filter by status (active, paused, closed, under_review)

✅ **Items Batch Retrieval**
```bash
GET /items?ids={comma_separated_ids}
```
- Get full details for multiple items
- Max 20 items per request
- Returns complete item information

✅ **Items (Publishing)**
```bash
POST /items
```

✅ **Picture Upload**
```bash
POST /pictures/items/upload
```

## Endpoints with Permission Issues

Some endpoints may return 403 Forbidden depending on your token's permissions:

⚠️ **Domain Discovery (Category Prediction)**
```bash
GET /sites/{site_id}/domain_discovery/search
```
- Correct endpoint format confirmed
- May require additional scopes/permissions
- Fallback: Use manual category_id in product.yml

⚠️ **Search**
```bash
GET /sites/{site_id}/search
```
- Used for duplicate checking
- Fallback: Check only user's own items

✅ **Category Attributes**
```bash
GET /categories/{category_id}/attributes
```
- Works correctly to get required attributes
- Returns list of required and optional attributes for a category

## Token Scopes

Your current token has these scopes:
- offline_access
- read
- write
- Various admin and marketplace scopes

## Common Category IDs for Brazil (MLB)

- **MLB1051** - Celulares e Telefones (Phones)
- **MLB1648** - Informática (Computers)
- **MLB5726** - Eletrodomésticos (Home Appliances)
- **MLB1000** - Eletrônicos, Áudio e Vídeo (Electronics)
- **MLB1574** - Casa, Móveis e Decoração (Home & Furniture)
- **MLB1276** - Esportes e Fitness (Sports)
- **MLB1196** - Beleza e Cuidado Pessoal (Beauty)
- **MLB1368** - Brinquedos e Hobbies (Toys)
- **MLB1144** - Games (Video Games)
- **MLB1459** - Livros, Revistas e Comics (Books)

## Handling Permission Errors

The script automatically handles 403 errors by:
1. Using fallback categories
2. Skipping optional features (duplicate check, category prediction)
3. Continuing with core functionality (image upload, item creation)

## Getting Full Permissions

If you need full API access:
1. Go to https://developers.mercadolibre.com.br/
2. Check your app's requested scopes
3. Re-authorize with all necessary permissions
4. Update the token in `.env`

## Testing API Access

Test your token's permissions:
```bash
# Test user endpoint (should work)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://api.mercadolibre.com/users/YOUR_USER_ID

# Test domain discovery (may need additional permissions)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "https://api.mercadolibre.com/sites/MLB/domain_discovery/search?q=teste&limit=1"
```

## Important Notes

- Token expires after 6 hours
- Refresh token is valid for 6 months
- The script auto-refreshes expired tokens
- Rate limits apply (handled automatically)