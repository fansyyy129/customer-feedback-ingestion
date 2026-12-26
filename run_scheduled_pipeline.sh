#!/bin/zsh
set -eu
export MYSQL_PASSWORD="$(security find-generic-password -a fansy -s apple_reviews_mysql -w)"
cd "/Users/fansy/Projects/customer-feedback-ingestion"
exec /opt/anaconda3/envs/python01/bin/python AS_scripts/run_pipeline.py --apps Spotify Notion Todoist --max-pages 2
