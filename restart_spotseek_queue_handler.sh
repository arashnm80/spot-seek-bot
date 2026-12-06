#!/bin/bash
# The queue handler runs as a systemd unit with memory limits: systemd/spotseek-queue-handler.service
# It is not enabled at boot: cron @reboot runs this script after a delay, so private-router's exits are up first.

# remove folder of spotdl to bypass possible limitations from that side
rm -rf /root/.spotdl

systemctl restart spotseek-queue-handler
echo "spotseek-queue-handler restarted."
