#!/usr/bin/env bash
# جریان کامل: خرید → پرداخت → آماده‌سازی فروشنده → تحویل → نظر → امتیاز فروشنده
set -e
B=http://localhost:8123/api/v1
J() { python3 -c "import json,sys; d=json.load(sys.stdin); print(d$1)"; }

tok() { # $1=phone $2=pin(optional)
  code=$(curl -s -X POST $B/auth/otp/request -H 'Content-Type: application/json' \
    -d "{\"phone\":\"$1\",\"purpose\":\"login\"}" | J "['dev_code']")
  curl -s -X POST $B/auth/otp/verify -H 'Content-Type: application/json' \
    -d "{\"phone\":\"$1\",\"code\":\"$code\"${2:+,\"admin_pin\":\"$2\"}}" | J "['access_token']"
}

BUYER=$(tok 09120000004)
SELLER=$(tok 09120000002)

OFFER=$(curl -s "$B/markets/1/offers?page=1&page_size=1" -H "Authorization: Bearer $BUYER" | J "['items'][0]['id']")
curl -s -X POST $B/markets/1/cart/items -H "Authorization: Bearer $BUYER" -H 'Content-Type: application/json' \
  -d "{\"offer_id\":$OFFER,\"qty\":1}" >/dev/null
SPID=$(curl -s $B/markets/1/cart -H "Authorization: Bearer $BUYER" | J "['sellers'][0]['seller_profile_id']")

curl -s -X POST "$B/markets/1/checkout" -H "Authorization: Bearer $BUYER" -H 'Content-Type: application/json' \
  -H "Idempotency-Key: e2e-v14-$RANDOM" \
  -d "{\"deliveries\":[{\"seller_profile_id\":$SPID,\"method\":\"door\",\"address_text\":\"لابی برج\"}]}" > /tmp/co.json
OID=$(cat /tmp/co.json | J "['id']")
PID=$(cat /tmp/co.json | J "['payment']['id']")
echo "order=$OID payment_verify=$(curl -s -X POST "$B/payments/$PID/verify" -H "Authorization: Bearer $BUYER" -H 'Content-Type: application/json' -d '{}' | J "['status']")"

SUB=$(curl -s "$B/me/orders/$OID" -H "Authorization: Bearer $BUYER" | J "['seller_orders'][0]['id']")
curl -s -X POST "$B/seller/orders/$SUB/accept" -H "Authorization: Bearer $SELLER" -H 'Content-Type: application/json' -d '{}' >/dev/null
curl -s -X POST "$B/seller/orders/$SUB/prepare" -H "Authorization: Bearer $SELLER" -H 'Content-Type: application/json' -d '{}' >/dev/null
curl -s -X POST "$B/seller/orders/$SUB/ready" -H "Authorization: Bearer $SELLER" -H 'Content-Type: application/json' -d '{}' | J "['status']"

CODE=$(curl -s "$B/me/orders/$OID" -H "Authorization: Bearer $BUYER" | J "['seller_orders'][0]['delivery']['delivery_code']")
echo "deliver=$(curl -s -X POST "$B/seller/orders/$SUB/deliver" -H "Authorization: Bearer $SELLER" -H 'Content-Type: application/json' -d "{\"code\":\"$CODE\"}" | J "['status']")"

echo "review=$(curl -s -X POST "$B/me/seller-orders/$SUB/reviews" -H "Authorization: Bearer $BUYER" \
  -H 'Content-Type: application/json' -d '{"rating":4,"text":"بسته‌بندی خیلی خوب بود و سریع رسید، عالی."}' | J "['rating']")"

echo "--- seller_rating ---"
curl -s "$B/markets/1/offers/$OFFER" -H "Authorization: Bearer $BUYER" | J "['seller_rating']"
curl -s "$B/markets/1/offers/$OFFER/reviews" -H "Authorization: Bearer $BUYER" | J "['items'][0]['buyer_name']"
