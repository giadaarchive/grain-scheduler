# Grain scheduler
One approved gallery a day, at a random slot (9am / 3pm / 8pm Singapore), for 30 days.
- Add a look: `queue/NN_name/` with photos `01.jpg…` and `caption.txt` (line 1 title, then description).
- Plan the days: `python3 plan.py --days 30` → `schedule.json`.
- Results after 30 posts: `python3 report.py`.
- Post now (test): GitHub › Actions › Post to Grain › Run workflow › force = 1.
