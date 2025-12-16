import streamlit as st
from store import load_store, list_classes, set_active_class, create_class, delete_class, rename_class, save_store
from ui_style import inject_css

st.set_page_config(page_title="GA Timetable", layout="wide")
inject_css()

store = load_store()

# Sidebar: class selector + manage classes
st.sidebar.markdown("## Lớp học")
classes = list_classes(store)
active = store.get("active_class", classes[0] if classes else "Class A")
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

    st.caption("Đổi tên lớp")
    rename_to = st.text_input("Tên mới", placeholder="Ví dụ: CS417-02")
    if st.button("Đổi tên", use_container_width=True) and rename_to.strip():
        rename_class(store, store.get("active_class"), rename_to.strip())
        save_store(store)
        st.rerun()

    if st.button("Xoá lớp hiện tại", use_container_width=True):
        delete_class(store, store.get("active_class"))
        save_store(store)
        st.rerun()

st.title("GA Timetable Optimizer")
st.markdown(
    """
    <div class="card">
      <div class="muted">Ứng dụng có 2 trang:</div>
      <ul>
        <li><b>Quản lý lớp</b>: thêm/sửa môn; đặt ca cố định; đặt ca cấm; lưu cấu hình theo từng lớp.</li>
        <li><b>Lịch học</b>: chạy GA, hiển thị lịch random vs tối ưu, biểu đồ fitness.</li>
      </ul>
      <div class="muted">Chọn trang ở menu bên trái.</div>
    </div>
    """,
    unsafe_allow_html=True,
)
