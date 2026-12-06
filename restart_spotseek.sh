#!/bin/bash
# The web app runs as a systemd unit with memory limits: systemd/spotseek-web.service
systemctl restart spotseek-web
echo "spotseek-web restarted."
