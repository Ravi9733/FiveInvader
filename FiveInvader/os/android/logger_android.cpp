#include <os/logger.h>
#include <android/log.h>

void os::logger::Init()
{
    __android_log_write(ANDROID_LOG_INFO, "FiveInvader", "Android logger initialized");
}

void os::logger::Log(const std::string_view str, os::logger::ELogType type, const char* func)
{
    int priority = ANDROID_LOG_INFO;
    switch (type)
    {
        case ELogType::Warning: priority = ANDROID_LOG_WARN; break;
        case ELogType::Error: priority = ANDROID_LOG_ERROR; break;
        case ELogType::Utility: priority = ANDROID_LOG_DEBUG; break;
        default: break;
    }
    const std::string message = func ? fmt::format("[{}] {}", func, str) : std::string(str);
    __android_log_write(priority, "FiveInvader", message.c_str());
}
