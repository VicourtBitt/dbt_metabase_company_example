#!/bin/sh
# Creates every bucket listed in $BUCKETS on the RustFS S3 endpoint. Safe to re-run.
set -eu

ENDPOINT="http://rustfs:9000"

for bucket in $BUCKETS; do
    if aws --endpoint-url "$ENDPOINT" s3api head-bucket --bucket "$bucket" 2>/dev/null; then
        echo "Bucket '$bucket' already exists"
    else
        aws --endpoint-url "$ENDPOINT" s3api create-bucket --bucket "$bucket"
        echo "Bucket '$bucket' created"
    fi
done
