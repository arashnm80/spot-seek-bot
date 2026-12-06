# telegram spotify downloader bot: [@SpotSeekBot](https://t.me/SpotSeekBot)

**This project is intended for personal use only. Please do not use it for illegal purposes or in a production environment.**

Users are responsible for their actions and potential legal consequences. We do not support unauthorized downloading of copyrighted material and take no responsibility for user actions. Artists can send their copyright claims to the developer.

## how to use as the client
Send bot a link from spotify and it'll download it for you.
  - It can be a track link like this:
https://open.spotify.com/track/734dz1YaFITwawPpM25fSt
  - Or an album like this:
https://open.spotify.com/album/0Lg1uZvI312TPqxNWShFXL
  - Or a playlist like this:
https://open.spotify.com/playlist/37i9dQZF1DWX4UlFW6EJPs

## how to deploy as the developer (I'm writing this guide for ubuntu)
- general pre-install updates in ubuntu:
```
$ sudo apt update
$ sudo apt upgrade
$ sudo apt-get update
$ sudo apt-get upgrade
```
- clone the repo
- `proxychains4`:
  - `warp`: I got it as a side feature by installing [MHSanaei 3x-ui](https://github.com/MHSanaei/3x-ui). You might be able to install it via [fscarmen warp](https://github.com/fscarmen/warp) too.
  - install it via `sudo apt-get install proxychains4`
  - set warp proxy in `/etc/proxychains4.conf`
- copy `.env.example` to `.env` in the repo root and fill in secrets (see `.env.example` for key names). `variables.py` loads that file at import time; existing process environment is not overridden.
- set required variables in `variables.py` file:
  - `promote_channel_username` - set to a channel that bot promotes and is its admin (begining with `@`)
  - `warp_mode` - set to `False` if you don't have warp socks proxy
- install `pip`:
```
apt install python3-pip
```
- install necessary python modules (or read the requrements modules and install them one by one):
```
pip install -r requirements.txt
```
- `ffmpeg`:
  - install it via `apt install ffmpeg`
  - if didn't work correctly you can check another more complicated installation here: https://trac.ffmpeg.org/wiki/CompilationGuide/Ubuntu
- make scripts that run the bot executable:
- `music.db`:
  - create it from scratch via `create_database()` or use the saved one from before
  - weekly Git LFS snapshot: `backup_db_to_github.sh` (set `DB_BACKUP_REPO` in `.env` to a local clone of your private backup repo; uses sqlite `.backup`, not `cp`)
```
chmod +x restart_spotseek.sh restart_spotseek_queue_handler.sh backup_db_to_github.sh
```
install the systemd units (they cap memory and restart a crashed service); the restart scripts call them:
```
ln -sf $PWD/systemd/spotseek-web.service $PWD/systemd/spotseek-queue-handler.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now spotseek-web
```
The queue handler is not enabled at boot: cron starts it after a delay so private-router's exits are up first.

add this text to crontab (change with the path you've cloned repository):
```
# spotseek
## run main scripts on reboot
@reboot /path/to/spot-seek-bot/restart_spotseek.sh
@reboot /path/to/spot-seek-bot/restart_spotseek_queue_handler.sh
## temp solution to reset every hour to free up memory
0 * * * * /path/to/spot-seek-bot/restart_spotseek.sh
## weekly sqlite backup to private github (Sunday 03:00 UTC)
0 3 * * 0 /path/to/spot-seek-bot/backup_db_to_github.sh
```
- reboot once to affect

## technical info about how this bot works
- When you send a spotify link to the bot it searches through its database and if it's the first time it sees this link it will download it with spotdl but if it has done it before it saves time by using previously downloaded files from database.
- I've set 30 seconds waiting time for 2 requests in a row from 1 user so it won't be spammed
- I've set log channel and database channel for the bot. It stores every downloaded song in database channel and use it as a storage and prints logs from everything to log channel (errors, user messags, ...)
- We use spotify api to get tracks from a valid link so you should sign up in https://developer.spotify.com/ and get your own token.
- All mp3 files are downloaded with high 320k quality.
- `health.py` checks every 6 hours (every hour after a bad result) whether the Spotify API still works and whether the Premium of the developer app's owner has expired. Every log channel message ends with the result. It runs inside the queue handler; check by hand with `venv/bin/python health.py`.

## csv files columns guide
- Note: starting template of each csv should be headers and **one empty new line** after them
### database csv columns
`date and time added` | `spotify track id` | `telegram audio id`
### users csv columns
`unique user id` | `last use date and time`

## TO-DO: ideas & bugs to fix & features to add
- [ ] support searching name of song by user
- [x] support inline mode
- [ ] option to enable or disable warp mode for everything (spotipy, spotdl, ...)
- [x] ~fix caption so it will be shown for repetitive tracks~
- [x] ~some musics metadata is not shown~
- [x] bot should send available tracks to users while new one is being downloaded with spotdl to use best of time.
- [ ] higher priority for first time users
- [x] ~only 1 single user can use the bot and it can't multitask~
- [ ] large mp3 download/upload via **private-router** (do not open a second Telethon session; private-router owns the user session)
- [x] ~searching in database algorithm isn't fast and efficient~
- [x] ~Download playlists with more thatn 100 songs~
- [ ] find a clean way to give access to database to next bot maintainers
- [ ] merge database of all spotify downloaders together
- [x] ~showing message to user when link from other services like deezer is sent.~
- [ ] find a way to shorten database (audio IDs are very long)
- [x] if all track_ids that a user wants already exists bypass normall routine and send all of them to him
- [x] ~test `portalocker` funcion from `db_csv_append` separately~
- [x] handle blocked by user link
- [x] manage too threads bug
- [x] ~regex should handle both http and https~
- [x] make `restart_spotseek.sh` work without reboot too
- [ ] restarting queue handler doesn't stop previous spotdl download so there might be an excessive mp3 file that might lead to creating wrong track
- [ ] add gif tutorial for bot in the start
- [ ] check out `zotify` capabilities
- [ ] lyrics
- [ ] send picture and info of link
- [ ] private playlist answer
- [ ] more features for premium users
- [ ] read track data without api key in similar way to https://spotify.detta.dev/

## errors
`YT-DLP`: probabely the ip is banned by youtube. change it to another.

Sandbox research (2026-08-20) and production wiring: [docs/yt-dlp-proxychains-research.md](docs/yt-dlp-proxychains-research.md).

## disclaimer

**This project is intended for personal use only. Please do not use it for illegal purposes or in a production environment.**

Users are responsible for their actions and potential legal consequences. We do not support unauthorized downloading of copyrighted material and take no responsibility for user actions. Artists can send their copyright claims to the developer.

## support and donate
### Give me energy with coffee:
- [BuyMeACoffee](https://www.buymeacoffee.com/Arashnm80) (🇺🇸 $)
- [Coffeete](https://www.coffeete.ir/Arashnm80) (🇮🇷 ريال)
### Continuous monthly support:
- [Patreon](https://www.patreon.com/Arashnm80) (🇺🇸 $)
- [HamiBash](https://hamibash.com/Arashnm80) (🇮🇷 ريال)