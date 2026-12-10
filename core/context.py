def globals(request):
    from .models import SystemSetting
    return {"kill_switch": SystemSetting.kill_switch_on()}
