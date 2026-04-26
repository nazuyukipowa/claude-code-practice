#!/usr/bin/env python3
"""毎日のカロリー計算・管理システム"""

import json
import os
from datetime import datetime, date, timedelta
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("TkAgg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

# ── データファイルパス ─────────────────────────────────────────────
DATA_FILE = Path(__file__).parent / "calorie_data.json"

# ── 内蔵食品データベース（100g または 1単位あたりのカロリー）─────────
FOOD_DB = {
    # 主食
    "ご飯（白米）": {"calories": 168, "unit": "g", "default_amount": 150},
    "ご飯（玄米）": {"calories": 165, "unit": "g", "default_amount": 150},
    "食パン": {"calories": 264, "unit": "g", "default_amount": 60},
    "うどん（茹で）": {"calories": 105, "unit": "g", "default_amount": 200},
    "そば（茹で）": {"calories": 132, "unit": "g", "default_amount": 200},
    "パスタ（茹で）": {"calories": 149, "unit": "g", "default_amount": 200},
    "ラーメン（1杯）": {"calories": 450, "unit": "個", "default_amount": 1},
    "おにぎり": {"calories": 180, "unit": "個", "default_amount": 1},
    # 肉・魚
    "鶏むね肉": {"calories": 116, "unit": "g", "default_amount": 100},
    "鶏もも肉": {"calories": 204, "unit": "g", "default_amount": 100},
    "豚ロース": {"calories": 263, "unit": "g", "default_amount": 100},
    "牛バラ肉": {"calories": 472, "unit": "g", "default_amount": 100},
    "サーモン": {"calories": 208, "unit": "g", "default_amount": 100},
    "マグロ（赤身）": {"calories": 125, "unit": "g", "default_amount": 100},
    "卵": {"calories": 76, "unit": "個", "default_amount": 1},
    # 野菜・豆
    "ブロッコリー": {"calories": 33, "unit": "g", "default_amount": 100},
    "トマト": {"calories": 19, "unit": "個", "default_amount": 150},
    "キャベツ": {"calories": 23, "unit": "g", "default_amount": 100},
    "ほうれん草": {"calories": 20, "unit": "g", "default_amount": 100},
    "豆腐（木綿）": {"calories": 72, "unit": "g", "default_amount": 150},
    "納豆": {"calories": 200, "unit": "パック", "default_amount": 1},
    # 乳製品
    "牛乳": {"calories": 67, "unit": "g", "default_amount": 200},
    "ヨーグルト（無糖）": {"calories": 62, "unit": "g", "default_amount": 100},
    "チーズ（スライス）": {"calories": 63, "unit": "枚", "default_amount": 1},
    # 果物
    "バナナ": {"calories": 86, "unit": "本", "default_amount": 1},
    "りんご": {"calories": 54, "unit": "個", "default_amount": 1},
    "みかん": {"calories": 45, "unit": "個", "default_amount": 1},
    # 菓子・飲み物
    "コーラ（350ml）": {"calories": 147, "unit": "本", "default_amount": 1},
    "緑茶": {"calories": 2, "unit": "g", "default_amount": 200},
    "コーヒー（ブラック）": {"calories": 4, "unit": "杯", "default_amount": 1},
    "カフェラテ": {"calories": 90, "unit": "杯", "default_amount": 1},
    "ポテトチップス": {"calories": 554, "unit": "g", "default_amount": 60},
    "チョコレート": {"calories": 558, "unit": "g", "default_amount": 30},
    # 外食
    "カレーライス": {"calories": 600, "unit": "皿", "default_amount": 1},
    "牛丼": {"calories": 650, "unit": "杯", "default_amount": 1},
    "ハンバーガー": {"calories": 290, "unit": "個", "default_amount": 1},
    "寿司（1貫）": {"calories": 50, "unit": "貫", "default_amount": 10},
    "弁当（幕の内）": {"calories": 550, "unit": "個", "default_amount": 1},
    "唐揚げ": {"calories": 307, "unit": "g", "default_amount": 100},
    "餃子（1個）": {"calories": 40, "unit": "個", "default_amount": 5},
    "みそ汁": {"calories": 40, "unit": "杯", "default_amount": 1},
}

MEAL_TYPES = ["朝食", "昼食", "夕食", "間食"]

ACTIVITY_LEVELS = {
    "1": ("ほぼ運動なし（デスクワーク中心）", 1.2),
    "2": ("軽い運動（週1〜3回）", 1.375),
    "3": ("適度な運動（週3〜5回）", 1.55),
    "4": ("活発な運動（週6〜7回）", 1.725),
    "5": ("超活発（肉体労働や毎日激しい運動）", 1.9),
}

# ── データ管理 ────────────────────────────────────────────────────
def load_data():
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"profile": {}, "logs": {}, "custom_foods": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def today_str():
    return date.today().isoformat()

def get_food_db(data):
    db = dict(FOOD_DB)
    db.update(data.get("custom_foods", {}))
    return db

# ── BMR / TDEE 計算 ───────────────────────────────────────────────
def calc_bmr(profile):
    age = profile["age"]
    height = profile["height"]
    weight = profile["weight"]
    if profile["gender"] == "男性":
        return 88.362 + (13.397 * weight) + (4.799 * height) - (5.677 * age)
    else:
        return 447.593 + (9.247 * weight) + (3.098 * height) - (4.330 * age)

def calc_tdee(profile):
    bmr = calc_bmr(profile)
    factor = ACTIVITY_LEVELS[profile["activity_level"]][1]
    return bmr * factor

# ── 表示ユーティリティ ────────────────────────────────────────────
def clear():
    os.system("cls" if os.name == "nt" else "clear")

def separator(char="─", width=50):
    print(char * width)

def header(title):
    separator("═")
    print(f"  {title}")
    separator("═")

def pause():
    input("\n  Enter キーで戻る...")

# ── プロフィール設定 ──────────────────────────────────────────────
def setup_profile(data):
    clear()
    header("プロフィール設定")
    p = data.get("profile", {})

    name = input(f"  お名前 [{p.get('name', '')}]: ").strip()
    if name:
        p["name"] = name

    while True:
        try:
            age = input(f"  年齢 [{p.get('age', '')}]: ").strip()
            if age:
                p["age"] = int(age)
            elif "age" not in p:
                print("  年齢を入力してください。")
                continue
            break
        except ValueError:
            print("  数値を入力してください。")

    print("  性別: 1=男性  2=女性")
    while True:
        gender_in = input(f"  [{p.get('gender', '')}]: ").strip()
        if gender_in == "1":
            p["gender"] = "男性"
            break
        elif gender_in == "2":
            p["gender"] = "女性"
            break
        elif "gender" in p:
            break
        else:
            print("  1 か 2 を入力してください。")

    while True:
        try:
            height = input(f"  身長 (cm) [{p.get('height', '')}]: ").strip()
            if height:
                p["height"] = float(height)
            elif "height" not in p:
                print("  身長を入力してください。")
                continue
            break
        except ValueError:
            print("  数値を入力してください。")

    while True:
        try:
            weight = input(f"  体重 (kg) [{p.get('weight', '')}]: ").strip()
            if weight:
                p["weight"] = float(weight)
            elif "weight" not in p:
                print("  体重を入力してください。")
                continue
            break
        except ValueError:
            print("  数値を入力してください。")

    print()
    print("  活動レベルを選んでください:")
    for k, (label, _) in ACTIVITY_LEVELS.items():
        print(f"    {k}. {label}")
    while True:
        lvl = input(f"  [{p.get('activity_level', '2')}]: ").strip() or p.get("activity_level", "2")
        if lvl in ACTIVITY_LEVELS:
            p["activity_level"] = lvl
            break
        print("  1〜5 を入力してください。")

    data["profile"] = p
    bmr = calc_bmr(p)
    tdee = calc_tdee(p)
    print()
    separator()
    print(f"  BMR（基礎代謝）: {bmr:.0f} kcal/日")
    print(f"  TDEE（消費カロリー）: {tdee:.0f} kcal/日")
    separator()
    print()

    use_tdee = input(f"  目標カロリーを TDEE ({tdee:.0f} kcal) にしますか？ [Y/n]: ").strip().lower()
    if use_tdee != "n":
        p["target_calories"] = int(tdee)
    else:
        while True:
            try:
                target = input("  目標カロリー (kcal): ").strip()
                p["target_calories"] = int(target)
                break
            except ValueError:
                print("  数値を入力してください。")

    save_data(data)
    print(f"\n  目標カロリー: {p['target_calories']} kcal/日 に設定しました。")
    pause()

# ── 食事記録 ──────────────────────────────────────────────────────
def add_meal(data):
    food_db = get_food_db(data)
    food_names = list(food_db.keys())

    clear()
    header("食事を記録する")

    print("  食品名を入力（一部でも可）または番号で選択:")
    print()

    search = input("  検索: ").strip()
    if not search:
        return

    matched = [f for f in food_names if search in f]
    if not matched:
        print(f"  「{search}」に一致する食品が見つかりません。")
        pause()
        return

    if len(matched) == 1:
        food_name = matched[0]
    else:
        for i, name in enumerate(matched, 1):
            info = food_db[name]
            print(f"  {i:2}. {name}  ({info['calories']} kcal / {info.get('default_amount', 100)}{info['unit']})")
        print()
        while True:
            try:
                idx = int(input("  番号を選択: ")) - 1
                if 0 <= idx < len(matched):
                    food_name = matched[idx]
                    break
                print(f"  1〜{len(matched)} を入力してください。")
            except ValueError:
                print("  数値を入力してください。")

    info = food_db[food_name]
    default_amt = info.get("default_amount", 100)
    unit = info["unit"]
    kcal_per_unit = info["calories"]

    print()
    print(f"  選択: {food_name}  ({kcal_per_unit} kcal / {default_amt}{unit})")

    while True:
        try:
            amt_in = input(f"  量 ({unit}) [{default_amt}]: ").strip() or str(default_amt)
            amount = float(amt_in)
            break
        except ValueError:
            print("  数値を入力してください。")

    if unit == "g":
        calories = kcal_per_unit * amount / 100
    else:
        calories = kcal_per_unit * amount

    print()
    print("  食事タイプ:")
    for i, mt in enumerate(MEAL_TYPES, 1):
        print(f"    {i}. {mt}")
    current_hour = datetime.now().hour
    default_meal = "1" if current_hour < 10 else "2" if current_hour < 14 else "3" if current_hour < 19 else "4"
    while True:
        mt_in = input(f"  [{default_meal}]: ").strip() or default_meal
        if mt_in in [str(i) for i in range(1, 5)]:
            meal_type = MEAL_TYPES[int(mt_in) - 1]
            break
        print("  1〜4 を入力してください。")

    entry = {
        "food": food_name,
        "amount": amount,
        "unit": unit,
        "calories": round(calories, 1),
        "meal_type": meal_type,
        "time": datetime.now().strftime("%H:%M"),
    }

    today = today_str()
    if today not in data["logs"]:
        data["logs"][today] = {"meals": []}
    data["logs"][today]["meals"].append(entry)

    total = sum(m["calories"] for m in data["logs"][today]["meals"])
    data["logs"][today]["total_calories"] = round(total, 1)
    save_data(data)

    print()
    separator()
    print(f"  記録: {food_name} {amount}{unit}  →  {calories:.0f} kcal")
    print(f"  本日の合計: {total:.0f} kcal", end="")
    if data["profile"].get("target_calories"):
        target = data["profile"]["target_calories"]
        remaining = target - total
        if remaining >= 0:
            print(f"  (残り {remaining:.0f} kcal)", end="")
        else:
            print(f"  (超過 {-remaining:.0f} kcal ⚠️)", end="")
    print()
    separator()
    pause()

# ── 今日のサマリー ────────────────────────────────────────────────
def show_today(data):
    clear()
    header(f"本日の記録  {today_str()}")

    today = today_str()
    log = data["logs"].get(today, {"meals": []})
    meals = log.get("meals", [])

    if not meals:
        print("  まだ食事が記録されていません。")
        pause()
        return

    total = 0
    for mt in MEAL_TYPES:
        mt_meals = [m for m in meals if m["meal_type"] == mt]
        if not mt_meals:
            continue
        print(f"\n  【{mt}】")
        for m in mt_meals:
            print(f"    {m['time']}  {m['food']}  {m['amount']}{m['unit']}  {m['calories']:.0f} kcal")
        mt_total = sum(m["calories"] for m in mt_meals)
        print(f"           小計: {mt_total:.0f} kcal")
        total += mt_total

    print()
    separator()
    print(f"  合計: {total:.0f} kcal")
    if data["profile"].get("target_calories"):
        target = data["profile"]["target_calories"]
        remaining = target - total
        bar_filled = int(min(total / target, 1.0) * 30)
        bar = "█" * bar_filled + "░" * (30 - bar_filled)
        pct = total / target * 100
        print(f"  目標: {target} kcal  (達成率 {pct:.0f}%)")
        print(f"  [{bar}]")
        if remaining >= 0:
            print(f"  残り: {remaining:.0f} kcal")
        else:
            print(f"  超過: {-remaining:.0f} kcal ⚠️")
    separator()
    pause()

# ── BMR / TDEE 表示 ───────────────────────────────────────────────
def show_bmr(data):
    clear()
    header("BMR / TDEE 計算結果")
    p = data.get("profile", {})
    if not p.get("age"):
        print("  先にプロフィールを設定してください。")
        pause()
        return

    bmr = calc_bmr(p)
    tdee = calc_tdee(p)
    lvl_label = ACTIVITY_LEVELS[p["activity_level"]][0]

    print(f"  名前: {p.get('name', '未設定')}")
    print(f"  性別: {p['gender']}  年齢: {p['age']}歳")
    print(f"  身長: {p['height']} cm  体重: {p['weight']} kg")
    print(f"  活動レベル: {lvl_label}")
    separator()
    print(f"  BMR（基礎代謝量）    : {bmr:>7.0f} kcal/日")
    print(f"  TDEE（総消費カロリー）: {tdee:>7.0f} kcal/日")
    separator()
    print("  目安:")
    print(f"    ダイエット    (-500 kcal): {tdee-500:.0f} kcal/日")
    print(f"    現状維持              : {tdee:.0f} kcal/日")
    print(f"    増量         (+300 kcal): {tdee+300:.0f} kcal/日")
    separator()
    pause()

# ── 履歴表示 ──────────────────────────────────────────────────────
def show_history(data):
    clear()
    header("カロリー履歴（直近7日間）")

    logs = data.get("logs", {})
    if not logs:
        print("  履歴がありません。")
        pause()
        return

    dates = sorted(logs.keys())[-7:]
    target = data["profile"].get("target_calories", 0)

    print(f"  {'日付':<12} {'合計':>8}  {'目標比':>8}  バー")
    separator()
    for d in dates:
        total = logs[d].get("total_calories", 0)
        if target:
            pct = total / target * 100
            bar = "█" * int(min(pct / 100, 1.5) * 20)
            ratio = f"{pct:>6.0f}%"
        else:
            bar = "█" * int(min(total / 2000, 1.5) * 20)
            ratio = "   ─  "
        print(f"  {d}  {total:>6.0f} kcal  {ratio}  {bar}")

    if target:
        totals = [logs[d].get("total_calories", 0) for d in dates]
        avg = sum(totals) / len(totals)
        print()
        print(f"  平均: {avg:.0f} kcal / 日  (目標: {target} kcal)")
    pause()

# ── グラフ表示 ────────────────────────────────────────────────────
def show_graph(data):
    if not MATPLOTLIB_AVAILABLE:
        print("  matplotlib がインストールされていません。")
        print("  pip install matplotlib を実行してください。")
        pause()
        return

    logs = data.get("logs", {})
    if len(logs) < 2:
        print("  グラフを表示するには2日以上のデータが必要です。")
        pause()
        return

    dates_sorted = sorted(logs.keys())[-30:]
    x = [datetime.strptime(d, "%Y-%m-%d") for d in dates_sorted]
    y = [logs[d].get("total_calories", 0) for d in dates_sorted]
    target = data["profile"].get("target_calories")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7))
    fig.suptitle("カロリー記録グラフ", fontsize=14, fontweight="bold")

    # 棒グラフ
    colors = []
    for cal in y:
        if target and cal > target * 1.1:
            colors.append("#e74c3c")
        elif target and cal < target * 0.85:
            colors.append("#3498db")
        else:
            colors.append("#2ecc71")

    ax1.bar(x, y, color=colors, alpha=0.8, width=0.7)
    if target:
        ax1.axhline(y=target, color="#e67e22", linestyle="--", linewidth=1.5, label=f"目標 {target} kcal")
        ax1.legend()
    ax1.set_ylabel("カロリー (kcal)")
    ax1.set_title("日別カロリー摂取量")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
    ax1.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, len(x) // 10)))
    fig.autofmt_xdate()

    # 累積折れ線（今月分）
    today = date.today()
    month_start = today.replace(day=1).isoformat()
    month_dates = [d for d in sorted(logs.keys()) if d >= month_start]
    if month_dates:
        mx = [datetime.strptime(d, "%Y-%m-%d") for d in month_dates]
        my_cum = []
        s = 0
        for d in month_dates:
            s += logs[d].get("total_calories", 0)
            my_cum.append(s)
        ax2.plot(mx, my_cum, color="#9b59b6", marker="o", markersize=4, linewidth=2)
        ax2.fill_between(mx, my_cum, alpha=0.2, color="#9b59b6")
        ax2.set_ylabel("累積カロリー (kcal)")
        ax2.set_title(f"{today.month}月の累積カロリー")
        ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
        fig.autofmt_xdate()

    plt.tight_layout()
    plt.show()

# ── カスタム食品登録 ──────────────────────────────────────────────
def add_custom_food(data):
    clear()
    header("カスタム食品を登録")
    name = input("  食品名: ").strip()
    if not name:
        return
    while True:
        try:
            calories = float(input("  カロリー (kcal): "))
            break
        except ValueError:
            print("  数値を入力してください。")
    unit = input("  単位 (例: g, 個, 杯) [g]: ").strip() or "g"
    while True:
        try:
            default_amount = float(input(f"  デフォルト量 [{unit}]: "))
            break
        except ValueError:
            print("  数値を入力してください。")

    if "custom_foods" not in data:
        data["custom_foods"] = {}
    data["custom_foods"][name] = {
        "calories": calories,
        "unit": unit,
        "default_amount": default_amount,
    }
    save_data(data)
    print(f"\n  「{name}」を登録しました。")
    pause()

# ── 記録削除 ──────────────────────────────────────────────────────
def delete_entry(data):
    clear()
    header("記録を削除")
    today = today_str()
    meals = data["logs"].get(today, {}).get("meals", [])
    if not meals:
        print("  本日の記録がありません。")
        pause()
        return

    for i, m in enumerate(meals, 1):
        print(f"  {i}. {m['time']} [{m['meal_type']}] {m['food']}  {m['calories']:.0f} kcal")
    print()
    try:
        idx = int(input("  削除する番号 (0でキャンセル): ")) - 1
    except ValueError:
        return
    if idx < 0:
        return
    if 0 <= idx < len(meals):
        removed = meals.pop(idx)
        total = sum(m["calories"] for m in meals)
        data["logs"][today]["total_calories"] = round(total, 1)
        save_data(data)
        print(f"\n  「{removed['food']}」の記録を削除しました。")
    pause()

# ── メインメニュー ────────────────────────────────────────────────
def main():
    data = load_data()

    while True:
        clear()
        header("カロリー管理システム")

        p = data.get("profile", {})
        if p.get("name"):
            print(f"  ようこそ、{p['name']} さん！")
        today = today_str()
        log = data["logs"].get(today, {})
        total_today = log.get("total_calories", 0)
        target = p.get("target_calories", 0)

        print(f"  本日 {today}  摂取: {total_today:.0f} kcal", end="")
        if target:
            remaining = target - total_today
            if remaining >= 0:
                print(f"  / 目標 {target} kcal  (残り {remaining:.0f})")
            else:
                print(f"  / 目標 {target} kcal  (超過 {-remaining:.0f} ⚠️)")
        else:
            print()

        separator()
        print("  1. 食事を記録する")
        print("  2. 今日のサマリー")
        print("  3. BMR / TDEE を見る")
        print("  4. 履歴を見る（7日間）")
        if MATPLOTLIB_AVAILABLE:
            print("  5. グラフを表示する")
        print("  6. カスタム食品を登録")
        print("  7. 記録を削除する")
        print("  8. プロフィール設定")
        print("  0. 終了")
        separator()

        choice = input("  選択: ").strip()
        if choice == "1":
            add_meal(data)
        elif choice == "2":
            show_today(data)
        elif choice == "3":
            show_bmr(data)
        elif choice == "4":
            show_history(data)
        elif choice == "5" and MATPLOTLIB_AVAILABLE:
            show_graph(data)
        elif choice == "6":
            add_custom_food(data)
        elif choice == "7":
            delete_entry(data)
        elif choice == "8":
            setup_profile(data)
            data = load_data()
        elif choice == "0":
            print("\n  お疲れ様でした！健康的な食生活を続けましょう。\n")
            break

if __name__ == "__main__":
    main()
