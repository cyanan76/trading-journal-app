
import streamlit as st
import sqlite3
import pandas as pd
import datetime

DB_PATH = "trading_journal_single.db"

# 🔧 基本設定：你可以改成你想要的帳號密碼
STUDENT_USERNAME = "hector"      # 學生登入名稱
TEACHER_PASSWORD ="071128"     # 老師後台密碼


# ---------- 資料庫相關 ----------

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            trade_date TEXT NOT NULL,
            instrument TEXT NOT NULL,
            direction TEXT NOT NULL,       -- 多單 / 空單
            entry_price REAL NOT NULL,
            stop_price REAL NOT NULL,
            exit_price REAL NOT NULL,
            position_size REAL,
            strategy TEXT,
            pre_plan TEXT,
            post_review TEXT,
            emotion_score INTEGER,
            r_multiple REAL
        )
        """
    )
    conn.commit()
    conn.close()


def calc_r_multiple(direction, entry, stop, exit_price):
    """以停損幅度為 1R 計算 R 倍數"""
    try:
        entry = float(entry)
        stop = float(stop)
        exit_price = float(exit_price)

        if direction == "多單 (Long)":
            risk = abs(entry - stop)
            if risk == 0:
                return None
            r = (exit_price - entry) / risk
        else:  # 空單
            risk = abs(stop - entry)
            if risk == 0:
                return None
            r = (entry - exit_price) / risk

        return round(r, 2)
    except Exception:
        return None


def add_trade(
    trade_date,
    instrument,
    direction,
    entry_price,
    stop_price,
    exit_price,
    position_size,
    strategy,
    pre_plan,
    post_review,
    emotion_score,
):
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    r_multiple = calc_r_multiple(direction, entry_price, stop_price, exit_price)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO trades (
            created_at, trade_date, instrument, direction,
            entry_price, stop_price, exit_price, position_size,
            strategy, pre_plan, post_review, emotion_score, r_multiple
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            created_at,
            trade_date,
            instrument,
            direction,
            float(entry_price),
            float(stop_price),
            float(exit_price),
            float(position_size) if position_size is not None else None,
            strategy,
            pre_plan,
            post_review,
            int(emotion_score) if emotion_score is not None else None,
            r_multiple,
        ),
    )
    conn.commit()
    conn.close()


def get_trades():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM trades ORDER BY trade_date DESC, id DESC", conn)
    conn.close()
    return df


def get_trade_by_id(trade_id: int):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        "SELECT * FROM trades WHERE id = ?", conn, params=(trade_id,)
    )
    conn.close()
    if df.empty:
        return None
    return df.iloc[0]


def update_trade(
    trade_id,
    trade_date,
    instrument,
    direction,
    entry_price,
    stop_price,
    exit_price,
    position_size,
    strategy,
    pre_plan,
    post_review,
    emotion_score,
):
    r_multiple = calc_r_multiple(direction, entry_price, stop_price, exit_price)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        UPDATE trades
        SET trade_date = ?, instrument = ?, direction = ?,
            entry_price = ?, stop_price = ?, exit_price = ?, position_size = ?,
            strategy = ?, pre_plan = ?, post_review = ?, emotion_score = ?, r_multiple = ?
        WHERE id = ?
        """,
        (
            trade_date,
            instrument,
            direction,
            float(entry_price),
            float(stop_price),
            float(exit_price),
            float(position_size) if position_size is not None else None,
            strategy,
            pre_plan,
            post_review,
            int(emotion_score) if emotion_score is not None else None,
            r_multiple,
            int(trade_id),
        ),
    )
    conn.commit()
    conn.close()


def delete_trade(trade_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM trades WHERE id = ?", (trade_id,))
    conn.commit()
    conn.close()


# ---------- UI：學生端 ----------

def student_login():
    st.subheader("小屌登入")
    username = st.text_input("江湖名號", "")
    login_btn = st.button("登入")

    if login_btn:
        if username.strip() == STUDENT_USERNAME:
            st.session_state["role"] = "student"
            st.success("登入成功，請開始吃西瓜 啃炸雞 種棉花 打籃球。")
        else:
            st.error("名單上無此黑奴。")
    elif st.session_state.get("role") == "student":
        st.info(f"目前已以黑奴身分登入（{STUDENT_USERNAME}）。")


def student_page():
    if st.session_state.get("role") != "student":
        st.warning("請先在上方完成黑奴實名制。")
        return

    st.subheader("✍ 填寫交易紀錄（臭黑奴）")
    st.caption("送出後你自己無法修改，只有白人能在後台更改。")

    with st.form("student_trade_form"):
        col1, col2 = st.columns(2)

        with col1:
            trade_date = st.date_input("交易日期", value=datetime.date.today())
            instrument = st.text_input("交易商品（如：XAUUSD、台指期、BTCUSDT）", "")

        with col2:
            direction = st.radio("方向", ["多單 (Long)", "空單 (Short)"], horizontal=True)
            entry_price = st.number_input("進場價", min_value=0.0, step=0.1)
            stop_price = st.number_input("停損價", min_value=0.0, step=0.1)
            exit_price = st.number_input("出場價", min_value=0.0, step=0.1)

        position_size = st.number_input(
            "部位大小（口數 / 張數 / 多少USDt，可不填則留 0）",
            min_value=0.0,
            step=1.0,
            value=0.0,
        )

        strategy = st.text_input("策略 / 訊號（如：突破、回調、區間震盪…）", "")

        pre_plan = st.text_area("進場前計畫 / 想法", "")
        post_review = st.text_area("出場後檢討（哪裡做得好 / 哪裡失誤）", "")

        emotion_score = st.slider("紀律 / 心態自評（1 = 爆炸；5 = 完全依計畫）", 1, 5, 3)

        submitted = st.form_submit_button("✅ 送出交易紀錄（送出後無法修改）")

        if submitted:
            if not instrument:
                st.error("請至少填寫交易商品。")
            elif entry_price <= 0 or stop_price <= 0 or exit_price <= 0:
                st.error("價格必須大於 0。")
            else:
                add_trade(
                    trade_date.strftime("%Y-%m-%d"),
                    instrument,
                    direction,
                    entry_price,
                    stop_price,
                    exit_price,
                    position_size if position_size > 0 else None,
                    strategy,
                    pre_plan,
                    post_review,
                    emotion_score,
                )
                r = calc_r_multiple(direction, entry_price, stop_price, exit_price)
                if r is not None:
                    st.success(f"已送出！本筆交易約為 {r} R（你本人無法再修改，白人警察才可後台調整）。")
                else:
                    st.success("已送出！(R 值無法計算，請白人在後台檢查停損與進出場價格)")

    # 學生可以「看」，但不能改
    st.markdown("### 📋 你的歷史工作紀錄")
    df = get_trades()
    if df.empty:
        st.info("目前尚無任何交易紀錄。")
    else:
        df_display = df[
            [
                "id",
                "trade_date",
                "instrument",
                "direction",
                "entry_price",
                "stop_price",
                "exit_price",
                "position_size",
                "strategy",
                "emotion_score",
                "r_multiple",
            ]
        ]
        st.dataframe(df_display, use_container_width=True)


# ---------- UI：老師後台 ----------

def teacher_page():
    st.subheader("📊 後台")

    pw = st.text_input("請輸入後台密碼", type="password")
    if pw != TEACHER_PASSWORD:
        st.warning("🔐 密碼錯誤或尚未輸入，無法查看後台內容。")
        return

    st.success("已登入後台。")

    df = get_trades()
    if df.empty:
        st.info("目前沒有任何交易紀錄。")
        return

    # 統計簡易指標
    st.markdown("### 整體表現統計")

    df_valid_r = df.dropna(subset=["r_multiple"])
    total_trades = len(df_valid_r)

    if total_trades > 0:
        wins = (df_valid_r["r_multiple"] > 0).sum()
        win_rate = wins / total_trades * 100
        avg_r = df_valid_r["r_multiple"].mean()
        total_r = df_valid_r["r_multiple"].sum()
    else:
        wins = 0
        win_rate = 0.0
        avg_r = 0.0
        total_r = 0.0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("總交易數", total_trades)
    col2.metric("勝場數", wins)
    col3.metric("平均 R", f"{avg_r:.2f}")
    col4.metric("總 R", f"{total_r:.2f}")

    st.markdown("---")

    st.markdown("### 交易明細（可供複盤）")
    df_display = df[
        [
            "id",
            "trade_date",
            "instrument",
            "direction",
            "entry_price",
            "stop_price",
            "exit_price",
            "position_size",
            "strategy",
            "emotion_score",
            "r_multiple",
            "pre_plan",
            "post_review",
        ]
    ]
    st.dataframe(df_display, use_container_width=True)

    # 下載 CSV
    csv = df_display.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇ 下載所有交易（CSV）",
        data=csv,
        file_name="trading_journal_single_student.csv",
        mime="text/csv",
    )

    st.markdown("---")
    st.markdown("### 🛠 修改 / 刪除單筆交易")

    trade_ids = df["id"].tolist()
    selected_id = st.selectbox("選擇欲編輯的交易 ID", trade_ids)

    trade_row = get_trade_by_id(selected_id)
    if trade_row is None:
        st.error("找不到該筆交易。")
        return

    with st.form("edit_trade_form"):
        col1, col2 = st.columns(2)

        with col1:
            trade_date = st.date_input(
                "交易日期",
                value=datetime.datetime.strptime(trade_row["trade_date"], "%Y-%m-%d").date(),
            )
            instrument = st.text_input("交易商品", trade_row["instrument"])

        with col2:
            direction = st.radio(
                "方向",
                ["多單 (Long)", "空單 (Short)"],
                index=0 if trade_row["direction"] == "多單 (Long)" else 1,
                horizontal=True,
            )
            entry_price = st.number_input(
                "進場價", min_value=0.0, step=0.1, value=float(trade_row["entry_price"])
            )
            stop_price = st.number_input(
                "停損價", min_value=0.0, step=0.1, value=float(trade_row["stop_price"])
            )
            exit_price = st.number_input(
                "出場價", min_value=0.0, step=0.1, value=float(trade_row["exit_price"])
            )

        position_size = st.number_input(
            "部位大小（可為 0）",
            min_value=0.0,
            step=1.0,
            value=float(trade_row["position_size"] if pd.notna(trade_row["position_size"]) else 0.0),
        )

        strategy = st.text_input("策略 / 訊號", trade_row["strategy"] or "")
        pre_plan = st.text_area("進場前計畫 / 想法", trade_row["pre_plan"] or "")
        post_review = st.text_area("出場後檢討", trade_row["post_review"] or "")
        emotion_score = st.slider(
            "紀律 / 心態自評", 1, 5, int(trade_row["emotion_score"] or 3)
        )

        col_btn1, col_btn2 = st.columns(2)
        update_btn = col_btn1.form_submit_button("💾 更新這筆交易")
        delete_btn = col_btn2.form_submit_button("🗑 刪除這筆交易")

        if update_btn:
            update_trade(
                trade_id=selected_id,
                trade_date=trade_date.strftime("%Y-%m-%d"),
                instrument=instrument,
                direction=direction,
                entry_price=entry_price,
                stop_price=stop_price,
                exit_price=exit_price,
                position_size=position_size,
                strategy=strategy,
                pre_plan=pre_plan,
                post_review=post_review,
                emotion_score=emotion_score,
            )
            st.success("已更新該筆交易紀錄。請重新整理頁面即可看到最新資料。")

        if delete_btn:
            delete_trade(selected_id)
            st.warning("已刪除該筆交易紀錄。請重新整理頁面。")


# ---------- 主程式 ----------

def main():
    st.set_page_config(
        page_title="黑奴交易日誌系統",
        page_icon="📈",
        layout="wide",
    )
    st.title("📈 黑奴交易紀錄與複盤系統")

    init_db()

    tab_student, tab_teacher = st.tabs(["🧑🏿‍🦲 黑奴端", "👮🏻 白人警察後台"])

    with tab_student:
        student_login()
        student_page()

    with tab_teacher:
        teacher_page()


if __name__ == "__main__":
    if "role" not in st.session_state:
        st.session_state["role"] = None
    main()
