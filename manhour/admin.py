from django import forms
from django.contrib import admin, messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.template.response import TemplateResponse

from .shared_login import check_shared_password, set_shared_password
from .models import (
    TaskMaster,
    WorkSession,
    Worker,
    WorkItem,
    BackgroundImage,
)


# 관리자 페이지에서 표를 예쁘게 보여주는 설정 (선택사항이지만 추천!)
class TaskMasterAdmin(admin.ModelAdmin):
    list_display = (
        "gibun_code",
        "description",
        "default_mh",
        "site",
    )  # 목록에 보여줄 컬럼들
    list_filter = ("site",)


class WorkSessionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "site",
        "shift_type",
        "is_active",
        "created_at",
    )
    list_filter = ("site", "is_active", "shift_type")
    search_fields = ("name",)


# 장고 관리소에 등록!
class BackgroundImageAdmin(admin.ModelAdmin):
    list_display = ("key", "image_url", "image_file", "video_file")
    search_fields = ("key",)
    exclude = ("youtube_url",)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "key" in form.base_fields:
            form.base_fields["key"].help_text = (
                "홈 배경: 영상 index_background_video, 사진 index_background_image, "
                "슬라이드 index_background_image_01, _02, …, 공통 예비 배경 index_background."
            )
        return form




class SharedPasswordForm(forms.Form):
    password = forms.CharField(
        label="새 포털 로그인 비밀번호", min_length=8, max_length=128,
        strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        validators=[validate_password],
    )
    confirm_password = forms.CharField(
        label="새 비밀번호 확인", max_length=128, strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, *args, role, **kwargs):
        super().__init__(*args, **kwargs)
        self.role = role

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirmation = cleaned.get("confirm_password")
        if password and confirmation and password != confirmation:
            self.add_error("confirm_password", "새 비밀번호가 일치하지 않습니다.")
        other_role = "admin" if self.role == "user" else "user"
        if password and check_shared_password(other_role, password):
            self.add_error("password", "다른 로그인 유형의 비밀번호와 다른 값을 입력하세요.")
        return cleaned


def shared_password_view(request, role):
    if not request.user.is_superuser:
        raise PermissionDenied
    role_label = "관리자" if role == "admin" else "일반"
    form = SharedPasswordForm(
        request.POST if request.method == "POST" else None, role=role
    )
    if request.method == "POST" and form.is_valid():
        set_shared_password(role, form.cleaned_data["password"])
        messages.success(request, f"{role_label} 로그인 비밀번호를 변경했습니다.")
        return redirect("admin:index")
    return TemplateResponse(request, "admin/shared_user_password.html", {
        **admin.site.each_context(request),
        "title": f"{role_label} 로그인 비밀번호 변경",
        "form": form,
    })


admin.site.index_template = "admin/operations_index.html"
admin.site.register(TaskMaster, TaskMasterAdmin)
admin.site.register(WorkSession, WorkSessionAdmin)
admin.site.register(Worker)
admin.site.register(WorkItem)
admin.site.register(BackgroundImage, BackgroundImageAdmin)
