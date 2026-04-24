def get_or_init_state(session_state) -> dict:
    if "attendance_state" not in session_state:
        session_state["attendance_state"] = {
            "data_source": "上传文件",
            "mock_dataset": "基础样例",
            "employees_files": [],
            "punches_files": [],
            "time_threshold_minutes": 5,
            "similarity_threshold": 0.7,
            "min_shared_days": 5,
            "compact_sample_size": 50,
            "result": None,
        }
    return session_state["attendance_state"]
