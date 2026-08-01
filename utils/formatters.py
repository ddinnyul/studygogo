def format_duration(seconds):
    """
    초 단위 시간을 "N시간 M분 S초" 형태의 읽기 쉬운 문자열로 변환하는 함수.
    여러 화면(기록 목록, 대시보드 통계 등)에서 공통으로 사용한다.

    Args:
        seconds (int 또는 None): 초 단위 시간

    Returns:
        str: 예) 3725 -> "1시간 2분 5초", 45 -> "45초", 0 또는 None -> "0초"
    """
    if not seconds:
        return "0초"

    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours}시간 {minutes}분 {secs}초"
    elif minutes > 0:
        return f"{minutes}분 {secs}초"
    else:
        return f"{secs}초"