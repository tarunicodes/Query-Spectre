"""Streamlit UI for the Oracle Database AI Agent."""

import streamlit as st

from database import check_connection, execute_query, get_schema
from gemini_agent import explain_result, generate_sql
from sql_validator import validate_sql

st.set_page_config(page_title="Oracle Database AI Agent", page_icon="O", layout="centered")
st.title("Oracle Database AI Agent")
st.caption("Ask questions about your Oracle database in natural language.")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.subheader("Connection")
    connected, connection_message = check_connection()
    (st.success if connected else st.error)(connection_message)
    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("details"):
            details = message["details"]
            with st.expander("Query details"):
                st.code(details["sql"], language="sql")
                st.json(details["result"])

question = st.chat_input("Ask a question about the database")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Inspecting the schema and querying Oracle..."):
                schema = get_schema()
                sql = generate_sql(question, schema)
                valid, validated_sql = validate_sql(sql)
                if not valid:
                    raise ValueError(validated_sql)
                try:
                    result = execute_query(validated_sql)
                except Exception as query_error:
                    # Send the exact SQL and Oracle error back to Gemini for repair.
                    sql = generate_sql(question, schema, str(query_error), validated_sql)
                    valid, validated_sql = validate_sql(sql)
                    if not valid:
                        raise ValueError(validated_sql) from query_error
                    result = execute_query(validated_sql)
                answer = explain_result(question, validated_sql, result)
            st.markdown(answer)
            with st.expander("Query details"):
                st.code(validated_sql, language="sql")
                st.json(result)
            st.session_state.messages.append({
                "role": "assistant", "content": answer,
                "details": {"sql": validated_sql, "result": result},
            })
        except Exception as exc:
            message = f"I couldn't answer that from the database: {exc}"
            st.error(message)
            st.session_state.messages.append({"role": "assistant", "content": message})