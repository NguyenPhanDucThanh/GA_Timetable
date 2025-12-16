# GA Timetable Optimizer (Multi-class, nicer UI)

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Key upgrades
- Multi-class management in sidebar (create/rename/delete).
- Each class has its own courses + constraints + GA parameters.
- Fixed assignments per course (Auto or lock a specific slot).
- Improved layout and simple CSS styling.
- Save triggers rerun so the UI updates immediately.

## Data persistence
All data is stored in `data_store.json` next to the app.
