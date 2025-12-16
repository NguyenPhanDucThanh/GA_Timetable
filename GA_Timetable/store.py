"""
Multi-class JSON storage for Streamlit.
- Persist multiple classes in one file: data_store.json
- Active class is selected in the sidebar.

Schema:
{
  "active_class": "Class A",
  "classes": {
     "Class A": { ...class_config... },
     "CS417": { ...class_config... }
  }
}
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_CLASS = {
    "courses": [
        {"code": "CS101", "name": "Intro to CS"},
        {"code": "MA101", "name": "Discrete Math"},
        {"code": "NW101", "name": "Computer Networks"},
        {"code": "AI101", "name": "Intro to AI"},
        {"code": "SE101", "name": "Software Engineering"},
    ],
    "global_forbidden": ["Fri Evening"],
    "course_forbidden": {"MA101": ["Mon Evening"]},
    "fixed_assignments": {},
    "soft_weights": {
        "prefer_morning": 4,
        "avoid_evening": 3,
        "avoid_consecutive": 6,
        "spread_days": 2
    },
    "hard_penalty": 10000,
    "ga_params": {
        "population_size": 80,
        "generations": 250,
        "crossover_rate": 0.9,
        "mutation_rate": 0.25,
        "tournament_k": 3,
        "elitism": 2,
        "seed": 42
    }
}

DEFAULT_STORE = {
    "active_class": "Class A",
    "classes": {"Class A": DEFAULT_CLASS}
}

def _store_path() -> Path:
    return Path(__file__).resolve().parent / "data_store.json"

def load_store() -> Dict[str, Any]:
    p = _store_path()
    if not p.exists():
        save_store(DEFAULT_STORE)
        return json.loads(json.dumps(DEFAULT_STORE))
    try:
        obj = json.loads(p.read_text(encoding="utf-8"))
        # migrate old single-class schema if found
        if "classes" not in obj:
            migrated = {"active_class": obj.get("class_name", "Class A"), "classes": {}}
            cls_name = migrated["active_class"]
            migrated["classes"][cls_name] = {
                "courses": obj.get("courses", DEFAULT_CLASS["courses"]),
                "global_forbidden": obj.get("global_forbidden", DEFAULT_CLASS["global_forbidden"]),
                "course_forbidden": obj.get("course_forbidden", DEFAULT_CLASS["course_forbidden"]),
                "fixed_assignments": obj.get("fixed_assignments", DEFAULT_CLASS["fixed_assignments"]),
                "soft_weights": obj.get("soft_weights", DEFAULT_CLASS["soft_weights"]),
                "hard_penalty": obj.get("hard_penalty", DEFAULT_CLASS["hard_penalty"]),
                "ga_params": obj.get("ga_params", DEFAULT_CLASS["ga_params"]),
            }
            save_store(migrated)
            return migrated
        # ensure active exists
        active = obj.get("active_class")
        if not active or active not in obj.get("classes", {}):
            # pick first class
            classes = obj.get("classes", {})
            if classes:
                obj["active_class"] = list(classes.keys())[0]
            else:
                obj = json.loads(json.dumps(DEFAULT_STORE))
        return obj
    except Exception:
        save_store(DEFAULT_STORE)
        return json.loads(json.dumps(DEFAULT_STORE))

def save_store(store: Dict[str, Any]) -> None:
    p = _store_path()
    p.write_text(json.dumps(store, ensure_ascii=False, indent=2), encoding="utf-8")

def list_classes(store: Dict[str, Any]) -> List[str]:
    return sorted(list((store.get("classes") or {}).keys()))

def get_active_name(store: Dict[str, Any]) -> str:
    return str(store.get("active_class", "Class A"))

def get_active_class(store: Dict[str, Any]) -> Dict[str, Any]:
    name = get_active_name(store)
    return (store.get("classes") or {}).get(name, json.loads(json.dumps(DEFAULT_CLASS)))

def set_active_class(store: Dict[str, Any], name: str) -> None:
    if name in (store.get("classes") or {}):
        store["active_class"] = name

def ensure_class_exists(store: Dict[str, Any], name: str) -> None:
    store.setdefault("classes", {})
    if name not in store["classes"]:
        store["classes"][name] = json.loads(json.dumps(DEFAULT_CLASS))

def create_class(store: Dict[str, Any], name: str) -> None:
    ensure_class_exists(store, name)
    store["active_class"] = name

def delete_class(store: Dict[str, Any], name: str) -> None:
    classes = store.get("classes") or {}
    if name in classes and len(classes) > 1:
        classes.pop(name)
        # reset active
        store["active_class"] = list(classes.keys())[0]

def rename_class(store: Dict[str, Any], old: str, new: str) -> None:
    classes = store.get("classes") or {}
    if old not in classes or not new or new in classes:
        return
    classes[new] = classes.pop(old)
    if store.get("active_class") == old:
        store["active_class"] = new

def update_active_class(store: Dict[str, Any], cls_data: Dict[str, Any]) -> None:
    store.setdefault("classes", {})
    store["classes"][get_active_name(store)] = cls_data
