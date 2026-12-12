#!/bin/bash
mkdir -p out
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
while read name url; do
  code=$(curl -sL -A "$UA" -H 'Accept-Language: pt-PT,pt;q=0.9' -m 30 -o out/$name.curl.html -w '%{http_code}' "$url")
  echo "$name curl=$code size=$(wc -c < out/$name.curl.html)" | tee -a out/summary.txt
done < probe/urls.txt
