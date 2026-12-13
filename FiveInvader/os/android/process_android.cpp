#include <os/process.h>
#include <unistd.h>
#include <limits.h>

std::filesystem::path os::process::GetExecutablePath()
{
    char path[PATH_MAX] = {};
    const auto length = readlink("/proc/self/exe", path, sizeof(path) - 1);
    return length > 0 ? std::filesystem::path(std::string(path, static_cast<size_t>(length)))
                      : std::filesystem::current_path();
}
std::filesystem::path os::process::GetExecutableRoot() { return GetExecutablePath().parent_path(); }
std::filesystem::path os::process::GetWorkingDirectory() { return std::filesystem::current_path(); }
bool os::process::SetWorkingDirectory(const std::filesystem::path& path)
{
    std::error_code error;
    std::filesystem::current_path(path, error);
    return !error;
}
bool os::process::StartProcess(const std::filesystem::path&, const std::vector<std::string>&, std::filesystem::path)
{
    return false;
}
void os::process::CheckConsole() { g_consoleVisible = false; }
void os::process::ShowConsole() {}
