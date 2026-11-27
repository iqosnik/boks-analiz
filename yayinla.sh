#!/bin/bash
# mobil/ klasörünü GitHub Pages'e yayınlar: https://iqosnik.github.io/boks-analiz
set -e
cd "$(dirname "$0")"
git push -q origin main
git branch -f gh-pages "$(git subtree split --prefix mobil main)"
git push -q -f origin gh-pages
echo "Yayınlandı: https://iqosnik.github.io/boks-analiz (1-2 dakika içinde güncellenir)"
