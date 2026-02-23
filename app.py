# app.py — Streamlit: этапы от аналитической сводки до генерации видео
import time

import streamlit as st

from core.kie_ai_client import check_video_status, generate_video
from core.pipeline import run_search
from core.script_generator import generate_script, update_prompt_and_subtitles_from_edits
from core.synthesizer import extract_formats_from_synthesis, generate_synthesis
from core.zapcap_client import add_subtitles, check_subtitles_status

STAGES = {
    "search": "1. Поиск и анализ",
    "synthesis": "2. Аналитическая сводка",
    "brief": "3. Ввод товара",
    "script": "4. Сценарий и правки",
    "generation": "5. Генерация видео",
}

TONES = [
    "информационная",
    "эмоциональная",
    "провокационная",
    "ASMR-спокойная",
    "юмористическая",
    "экспертная",
    "сторителлинг",
    "мотивационная",
]


def init_session():
    if "stage" not in st.session_state:
        st.session_state["stage"] = "search"
    if "synthesis" not in st.session_state:
        st.session_state["synthesis"] = ""
    if "brief" not in st.session_state:
        st.session_state["brief"] = {}
    if "script" not in st.session_state:
        st.session_state["script"] = {"scenario": "", "sora_prompt": "", "voiceover": "", "subtitles": ""}
    if "final_script" not in st.session_state:
        st.session_state["final_script"] = None
    if "search_query" not in st.session_state:
        st.session_state["search_query"] = ""


def sidebar():
    st.sidebar.header("Этапы")
    for key, label in STAGES.items():
        if key == st.session_state["stage"]:
            st.sidebar.markdown(f"**→ {label}**")
        else:
            st.sidebar.markdown(f"  {label}")


def render_search_page():
    st.header("Поиск и анализ Shorts")
    st.markdown("Введи запрос — по нему найдутся YouTube Shorts, скачаются, проанализируются через Gemini и запишутся в Google Таблицу. Затем можно перейти к сводке.")
    query = st.text_input(
        "Ключевые слова запроса",
        value=st.session_state.get("search_query", ""),
        placeholder="ручная соковыжималка",
        key="search_query_input",
    )
    if query:
        st.session_state["search_query"] = query

    clear_first = st.checkbox("Очистить таблицу перед поиском (оставить только новые ролики)", value=False, key="search_clear")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Запустить поиск и анализ", type="primary", key="search_run"):
            if not (query or "").strip():
                st.warning("Введи ключевые слова.")
            else:
                with st.spinner("Поиск, скачивание и анализ — может занять несколько минут…"):
                    result = run_search(query.strip(), clear_first=clear_first)
                if result["success"]:
                    st.session_state["search_query"] = query.strip()
                    st.success(result["message"])
                else:
                    st.error(result["message"])
    with col2:
        if st.button("Далее: аналитическая сводка"):
            st.session_state["stage"] = "synthesis"
            st.rerun()


def render_synthesis_page():
    st.header("Аналитическая сводка паттернов")
    keywords = st.session_state.get("search_query", "") or "товарная тематика"
    st.caption(f"Ключевые слова: {keywords}")

    if st.session_state.get("synthesis"):
        st.markdown(st.session_state["synthesis"])
        if st.button("Далее: ввод товара"):
            st.session_state["stage"] = "brief"
            st.rerun()
        return

    st.caption("Сводка строится по данным из таблицы. Если только что запускала поиск — данные уже по твоим ключевым словам.")
    if st.button("Сгенерировать сводку"):
        with st.spinner("Генерация сводки по данным таблицы..."):
            synthesis = generate_synthesis(ключевые_слова=keywords)
        if synthesis and "нет данных" not in synthesis.lower():
            st.session_state["synthesis"] = synthesis
            st.rerun()
        else:
            st.warning(synthesis or "Не удалось сгенерировать сводку. Проверьте таблицу и ключи API.")


def render_brief_page():
    st.header("Ввод данных о товаре")
    synthesis = st.session_state.get("synthesis", "")
    format_options = extract_formats_from_synthesis(synthesis) if synthesis else ["товар в действии", "распаковка", "до/после"]

    topic = st.text_input(
        "Тема / продукт / идея ролика *",
        value=st.session_state.get("brief", {}).get("topic", ""),
        placeholder="Например: кухонный органайзер с AliExpress, "
        "или: как начать инвестировать, "
        "или: абсурдный юмор про офис",
        key="brief_topic",
    )
    format_choice = st.selectbox("Формат *", options=format_options, key="brief_format")
    tone = st.selectbox("Тональность *", options=TONES, key="brief_tone")

    with st.expander("Дополнительно"):
        key_message = st.text_input(
            "Ключевой месседж / УТП",
            value=st.session_state.get("brief", {}).get("key_message", ""),
            placeholder="Главная мысль или уникальное преимущество",
            key="brief_key_message",
        )
        target_audience = st.text_input(
            "Целевая аудитория",
            value=st.session_state.get("brief", {}).get("target_audience", ""),
            placeholder="Кто должен это смотреть",
            key="brief_audience",
        )
        additional_context = st.text_area(
            "Дополнительный контекст",
            value=st.session_state.get("brief", {}).get("additional_context", ""),
            placeholder="Любые уточнения: стиль, референсы, "
            "что обязательно включить или исключить",
            height=100,
            key="brief_additional_context",
        )

    valid = topic.strip() and format_choice and tone
    if st.button("Сгенерировать сценарий", disabled=not valid):
        st.session_state["brief"] = {
            "topic": topic.strip(),
            "format": format_choice,
            "tone": tone,
            "key_message": (key_message or "").strip(),
            "target_audience": (target_audience or "").strip(),
            "additional_context": (additional_context or "").strip(),
        }
        with st.spinner("Генерация сценария..."):
            script = generate_script(st.session_state["synthesis"], st.session_state["brief"])
        st.session_state["script"] = script
        st.session_state["stage"] = "script"
        st.rerun()


def render_script_page():
    st.header("Сценарий и правки")
    script = st.session_state.get("script", {})
    scenario = st.text_area(
        "Сценарий по секундам",
        value=script.get("scenario", ""),
        height=400,
        key="edit_scenario",
    )
    sora_prompt = st.text_area(
        "Промпт для Sora",
        value=script.get("sora_prompt", ""),
        height=400,
        key="edit_sora_prompt",
    )
    st.subheader("Текст озвучки")
    st.caption(
        "Извлечён из промпта Sora. Если отредактируешь здесь — "
        "нажми «Обновить промпт из сценария», чтобы синхронизировать."
    )
    voiceover = st.text_area(
        "Озвучка",
        value=script.get("voiceover", ""),
        height=100,
        key="edit_voiceover",
    )
    subtitles = st.text_area(
        "Субтитры для Zapcap",
        value=script.get("subtitles", ""),
        height=200,
        key="edit_subtitles",
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🔄 Перегенерировать сценарий"):
            with st.spinner("Перегенерация..."):
                new_script = generate_script(st.session_state["synthesis"], st.session_state["brief"])
            st.session_state["script"] = new_script
            st.rerun()
    with col2:
        if st.button("🔄 Обновить промпт и озвучку из сценария"):
            with st.spinner("Обновление промпта и субтитров..."):
                updated = update_prompt_and_subtitles_from_edits(scenario, voiceover)
            st.session_state["script"] = {
                "scenario": scenario,
                "sora_prompt": updated.get("sora_prompt", sora_prompt),
                "voiceover": voiceover,
                "subtitles": updated.get("subtitles", subtitles),
            }
            st.rerun()
    with col3:
        if st.button("✅ Утвердить и отправить на генерацию"):
            st.session_state["final_script"] = {
                "scenario": scenario,
                "sora_prompt": sora_prompt,
                "voiceover": voiceover,
                "subtitles": subtitles,
            }
            st.session_state["stage"] = "generation"
            st.rerun()


def render_generation_page():
    st.header("Генерация видео")
    final = st.session_state.get("final_script")
    if not final:
        st.warning("Нет утверждённого сценария. Вернитесь к этапу 4.")
        return

    # Шаг 1: Kie AI (озвучка включена в промпт)
    with st.status("Генерация видео в Sora...", expanded=True) as status:
        result = generate_video(sora_prompt=final["sora_prompt"])
        if result.get("status") == "failed":
            status.update(label="Ошибка генерации", state="error")
            st.error(result.get("error", result))
            return
        video_id = result.get("video_id", "")
        while result.get("status") == "processing" and video_id:
            time.sleep(10)
            result = check_video_status(video_id)
            result["video_id"] = video_id
            st.write(f"Статус: {result.get('status', '')}...")
        if result.get("status") == "completed":
            status.update(label="Видео сгенерировано!", state="complete")
            st.video(result.get("video_url", ""))
        else:
            status.update(label="Ошибка генерации", state="error")
            st.error(result.get("error", result))
            return

    video_url = result.get("video_url", "")

    # Шаг 2: Zapcap — наложение субтитров (транскрипция из аудио + шаблон)
    with st.status("Наложение субтитров в Zapcap...", expanded=True) as sub_status:
        sub_result = add_subtitles(video_url=video_url, subtitles_text=final["subtitles"])
        if sub_result.get("status") == "failed":
            sub_status.update(label="Ошибка наложения субтитров", state="error")
            st.error(sub_result.get("error", sub_result))
            return
        zapcap_video_id = sub_result.get("video_id", "")
        task_id = sub_result.get("task_id", "")
        while sub_result.get("status") == "processing" and zapcap_video_id and task_id:
            time.sleep(10)
            sub_result = check_subtitles_status(video_id=zapcap_video_id, task_id=task_id)
            st.write(f"Статус: {sub_result.get('status', '')}...")
        if sub_result.get("status") == "completed":
            sub_status.update(label="Субтитры наложены!", state="complete")
            result_url = sub_result.get("result_url", "")
            if result_url:
                st.video(result_url)
                st.success("Готово! Финальное видео:")
                st.markdown(f"[Скачать видео]({result_url})")
            else:
                st.info("Задача завершена. Ссылка на результат не возвращена API.")
        else:
            sub_status.update(label="Ошибка наложения субтитров", state="error")
            st.error(sub_result.get("error", sub_result))


def main():
    st.set_page_config(page_title="Вирусное видео", layout="wide")
    init_session()
    sidebar()

    stage = st.session_state["stage"]
    if stage == "search":
        render_search_page()
    elif stage == "synthesis":
        render_synthesis_page()
    elif stage == "brief":
        render_brief_page()
    elif stage == "script":
        render_script_page()
    elif stage == "generation":
        render_generation_page()
    else:
        st.session_state["stage"] = "search"
        st.rerun()


if __name__ == "__main__":
    main()
