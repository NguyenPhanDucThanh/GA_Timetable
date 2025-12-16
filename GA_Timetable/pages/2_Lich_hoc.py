import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import random

from data import DAYS, PERIODS, all_slots, slot_label
from store import load_store, get_active_name, get_active_class, list_classes, set_active_class, save_store
from ga import GAConfig, run_ga
from fitness import compute_fitness
from ui_style import inject_css

st.set_page_config(page_title="Lịch học", layout="wide")
inject_css()

store = load_store()

# Sidebar class selection
st.sidebar.markdown("## Lớp học")
classes = list_classes(store)
active = get_active_name(store)
choice = st.sidebar.selectbox("Chọn lớp", options=classes, index=classes.index(active) if active in classes else 0)
if choice != active:
    set_active_class(store, choice)
    save_store(store)
    st.rerun()

cls = get_active_class(store)

st.title("Lịch học")
st.markdown(f"<span class='pill'>Lớp hiện tại: <b>{get_active_name(store)}</b></span>", unsafe_allow_html=True)

courses = cls.get("courses", [])
course_codes = [c.get("code","").strip() for c in courses if c.get("code","").strip()]
if len(course_codes) < 2:
    st.warning("Chưa đủ môn học. Hãy vào 'Quản lý lớp' để thêm môn và lưu.")
    st.stop()

label_to_slot = {slot_label(s): s for s in all_slots()}
global_forbidden = set(label_to_slot[l] for l in (cls.get("global_forbidden", []) or []) if l in label_to_slot)

course_forbidden = {}
for code, labels in (cls.get("course_forbidden", {}) or {}).items():
    course_forbidden[code] = set(label_to_slot[l] for l in (labels or []) if l in label_to_slot)

fixed = {}
fixed_conflicts = []
for code, label in (cls.get("fixed_assignments", {}) or {}).items():
    if label not in label_to_slot:
        continue
    slot = int(label_to_slot[label])
    # conflict check
    if slot in global_forbidden or slot in course_forbidden.get(code, set()):
        fixed_conflicts.append(f"{code} -> {label} (nằm trong ca cấm)")
    fixed[code] = slot

soft = cls.get("soft_weights", {}) or {}
hard_penalty = int(cls.get("hard_penalty", 10000))
gp = cls.get("ga_params", {}) or {}

def grid_from_chrom(chrom):
    grid = [["" for _ in PERIODS] for _ in DAYS]
    for code, slot in zip(course_codes, chrom):
        d = slot // len(PERIODS)
        p = slot % len(PERIODS)
        grid[d][p] = code
    return pd.DataFrame(grid, columns=PERIODS, index=DAYS)

st.subheader("Tóm tắt")
left, right = st.columns([1.2, 1])
with left:
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.write("Số môn:", len(course_codes))
    st.write("Ca cấm toàn cục:", [slot_label(s) for s in sorted(global_forbidden)] if global_forbidden else "(Không)")
    st.write("Môn cố định:", {k: slot_label(v) for k, v in fixed.items()} if fixed else "(Không)")
    st.markdown("</div>", unsafe_allow_html=True)

with right:
    run_disabled = len(fixed_conflicts) > 0
    run_btn = st.button("Run GA (Cập nhật)", type="primary", use_container_width=True, disabled=run_disabled)

if fixed_conflicts:
    st.error("Không thể chạy GA vì có xung đột giữa 'Môn cố định' và 'Ca cấm':\n- " + "\n- ".join(fixed_conflicts) +
             "\n\nHãy vào trang 'Quản lý lớp' và đổi 'Môn cố định' sang (Auto) hoặc chọn slot hợp lệ.")

# Baseline
random.seed(7)
baseline = random.sample(all_slots(), k=len(course_codes))
bfit, bfit_break = compute_fitness(baseline, course_codes, global_forbidden, course_forbidden, soft, hard_penalty)

if run_btn:
    cfg = GAConfig(
        population_size=int(gp.get("population_size", 80)),
        generations=int(gp.get("generations", 250)),
        crossover_rate=float(gp.get("crossover_rate", 0.9)),
        mutation_rate=float(gp.get("mutation_rate", 0.25)),
        tournament_k=int(gp.get("tournament_k", 3)),
        elitism=int(gp.get("elitism", 2)),
        seed=int(gp.get("seed", 42)),
    )
    best, hist = run_ga(cfg, course_codes, global_forbidden, course_forbidden, fixed, soft, hard_penalty)
    st.session_state["best"] = best
    st.session_state["hist"] = hist

c1, c2 = st.columns(2)
with c1:
    st.markdown("### Random baseline")
    st.dataframe(grid_from_chrom(baseline), use_container_width=True)
    st.write("Fitness:", bfit)
    st.json(bfit_break, expanded=False)

with c2:
    if "best" in st.session_state:
        best = st.session_state["best"]
        hist = st.session_state["hist"]
        st.markdown("### Optimized (GA)")
        st.dataframe(grid_from_chrom(best.chromosome), use_container_width=True)
        st.write("Fitness:", best.fitness)
        st.json(best.breakdown, expanded=False)

        st.markdown("### Fitness over generations")
        fig = plt.figure()
        plt.plot(hist)
        plt.xlabel("Generation")
        plt.ylabel("Best fitness so far")
        plt.title("GA Timetable Optimization")
        st.pyplot(fig, clear_figure=True)

        st.markdown("### Chi tiết gán môn → ca học")
        rows = [{"Course": code, "Slot": slot_label(slot), "Fixed": "Yes" if code in fixed else "No"} for code, slot in zip(course_codes, best.chromosome)]
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
    else:
        st.info("Bấm **Run GA** để tạo lịch tối ưu.")
