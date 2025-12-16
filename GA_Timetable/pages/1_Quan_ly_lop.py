import streamlit as st
import pandas as pd

from data import all_slots, slot_label
from store import (
    load_store, save_store, get_active_name, get_active_class, update_active_class,
    list_classes, set_active_class, create_class, delete_class, rename_class
)
from ui_style import inject_css

st.set_page_config(page_title="Quản lý lớp", layout="wide")
inject_css()

store = load_store()

# Sidebar: class selector (shared behavior)
st.sidebar.markdown("## Lớp học")
classes = list_classes(store)
active = get_active_name(store)
choice = st.sidebar.selectbox("Chọn lớp", options=classes, index=classes.index(active) if active in classes else 0)
if choice != active:
    set_active_class(store, choice)
    save_store(store)
    st.rerun()

st.sidebar.markdown("---")
with st.sidebar.expander("Quản lý danh sách lớp", expanded=False):
    new_name = st.text_input("Tạo lớp mới", placeholder="Ví dụ: CS417")
    if st.button("Tạo lớp", use_container_width=True) and new_name.strip():
        create_class(store, new_name.strip())
        save_store(store)
        st.rerun()

    rename_to = st.text_input("Đổi tên lớp", placeholder="Ví dụ: CS417-02")
    if st.button("Đổi tên", use_container_width=True) and rename_to.strip():
        rename_class(store, get_active_name(store), rename_to.strip())
        save_store(store)
        st.rerun()

    if st.button("Xoá lớp hiện tại", use_container_width=True):
        delete_class(store, get_active_name(store))
        save_store(store)
        st.rerun()

st.title("Quản lý lớp")
st.markdown(f"<span class='pill'>Lớp hiện tại: <b>{get_active_name(store)}</b></span>", unsafe_allow_html=True)

cls = get_active_class(store)

slot_map = {slot_label(s): s for s in all_slots()}
slot_labels = list(slot_map.keys())

# -------------------- 1) Courses --------------------
st.subheader("1) Danh sách môn học")
st.caption("Thêm/sửa/xóa môn học. Code môn phải duy nhất. Sau khi chỉnh xong, bấm **Lưu cấu hình lớp**.")
df = pd.DataFrame(cls.get("courses", []))
edited = st.data_editor(df, num_rows="dynamic", use_container_width=True, height=260)
courses = edited.fillna("").to_dict(orient="records")

codes = [c.get("code","").strip() for c in courses if c.get("code","").strip()]
valid_courses = len(codes) >= 2 and len(codes) == len(set(codes))
if not valid_courses:
    if len(codes) < 2:
        st.warning("Cần ít nhất 2 môn học.")
    if len(codes) != len(set(codes)):
        st.error("Code môn học bị trùng. Hãy sửa để mỗi môn có code duy nhất.")

cls["courses"] = courses
course_codes = [c.get("code","").strip() for c in courses if c.get("code","").strip()]

st.divider()

# -------------------- 2) Hard constraints --------------------
st.subheader("2) Ràng buộc cứng")
st.caption("Ca cấm toàn cục và ca cấm theo từng môn.")

default_global = cls.get("global_forbidden", [])
chosen_global = st.multiselect(
    "Ca cấm toàn cục",
    options=slot_labels,
    default=[x for x in default_global if x in slot_map],
)
cls["global_forbidden"] = chosen_global
global_forbidden_set = set(chosen_global)

course_forb = cls.get("course_forbidden", {}) or {}
if course_codes:
    pick = st.selectbox("Chọn môn để thiết lập ca cấm", options=course_codes)
    cur = course_forb.get(pick, [])
    chosen = st.multiselect(
        f"Ca cấm cho môn {pick}",
        options=slot_labels,
        default=[x for x in cur if x in slot_map],
        key=f"forb_{pick}",
    )
    course_forb[pick] = chosen
cls["course_forbidden"] = course_forb

st.divider()

# -------------------- 3) Fixed assignments with conflict checks --------------------
st.subheader("3) Gán ca học cố định")
st.caption("Chọn (Auto) nếu để GA tự xếp. Nếu chọn slot cố định, slot đó KHÔNG được nằm trong ca cấm (toàn cục hoặc của môn).")

fixed_raw = cls.get("fixed_assignments", {}) or {}
fixed = {}

conflicts = []
for code in course_codes:
    # course-specific forbidden labels
    c_forb = set((course_forb.get(code, []) or []))
    forbidden_for_this = global_forbidden_set | c_forb

    # options exclude forbidden
    options = ["(Auto)"] + [lbl for lbl in slot_labels if lbl not in forbidden_for_this]

    cur = fixed_raw.get(code, "(Auto)")
    # if current selection is forbidden, force Auto and record conflict
    if cur != "(Auto)" and cur in forbidden_for_this:
        conflicts.append(f"{code} -> {cur} (xung đột với ca cấm)")
        cur = "(Auto)"

    if cur not in options:
        cur = "(Auto)"

    choice = st.selectbox(code, options=options, index=options.index(cur), key=f"fix_{code}")
    if choice != "(Auto)":
        fixed[code] = choice

# show conflicts (if any)
if conflicts:
    st.error("Có xung đột giữa 'Môn cố định' và 'Ca cấm'. Hệ thống đã tự đưa các lựa chọn xung đột về (Auto):\n- " + "\n- ".join(conflicts))

cls["fixed_assignments"] = fixed

st.divider()

# -------------------- 4) Soft weights + GA params --------------------
st.subheader("4) Tham số tối ưu & GA")
sw = cls.get("soft_weights", {}) or {}
c1, c2 = st.columns(2)
with c1:
    sw["prefer_morning"] = st.slider("Ưu tiên ca sáng (bonus)", 0, 20, int(sw.get("prefer_morning", 4)))
    sw["spread_days"] = st.slider("Trải đều nhiều ngày (bonus)", 0, 10, int(sw.get("spread_days", 2)))
with c2:
    sw["avoid_evening"] = st.slider("Tránh ca tối (penalty)", 0, 20, int(sw.get("avoid_evening", 3)))
    sw["avoid_consecutive"] = st.slider("Tránh 2 ca liên tiếp (penalty)", 0, 30, int(sw.get("avoid_consecutive", 6)))
cls["soft_weights"] = sw

cls["hard_penalty"] = st.number_input("HARD_PENALTY", min_value=1000, max_value=100000, value=int(cls.get("hard_penalty", 10000)), step=500)

gp = cls.get("ga_params", {}) or {}
gp["population_size"] = st.number_input("Population", 20, 500, int(gp.get("population_size", 80)), 10)
gp["generations"] = st.number_input("Generations", 10, 2000, int(gp.get("generations", 250)), 10)
gp["crossover_rate"] = st.slider("Crossover rate", 0.0, 1.0, float(gp.get("crossover_rate", 0.9)), 0.05)
gp["mutation_rate"] = st.slider("Mutation rate", 0.0, 1.0, float(gp.get("mutation_rate", 0.25)), 0.05)
gp["tournament_k"] = st.number_input("Tournament k", 2, 10, int(gp.get("tournament_k", 3)), 1)
gp["elitism"] = st.number_input("Elitism", 0, 10, int(gp.get("elitism", 2)), 1)
gp["seed"] = st.number_input("Seed", 0, 9999, int(gp.get("seed", 42)), 1)
cls["ga_params"] = gp

st.divider()

# -------------------- Save --------------------
save_col1, save_col2 = st.columns([1, 2])
with save_col1:
    save_btn = st.button("Lưu cấu hình lớp", type="primary", disabled=not valid_courses, use_container_width=True)
with save_col2:
    st.markdown("<div class='muted'>Lưu sẽ cập nhật ngay dữ liệu của lớp hiện tại.</div>", unsafe_allow_html=True)

if save_btn:
    update_active_class(store, cls)
    save_store(store)
    st.success("Đã lưu. Sang trang 'Lịch học' để chạy GA.")
    st.rerun()
