"""Source checks for explicitly declared concealed work. No approval decision."""


def validate_hidden(item):
    if item.get("concealed"):
        if item["kind"] != "acceptance":
            raise ValueError("Chỉ ghi nhận công việc che khuất trên biên bản nghiệm thu")
        if not (item.get("attachment") and item.get("review_ref", "").strip()
                and item.get("confirmed") is True):
            raise ValueError("Thiếu tệp bằng chứng hoặc tham chiếu xác nhận của người có thẩm quyền")
