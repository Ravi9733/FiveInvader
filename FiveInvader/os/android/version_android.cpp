#include <os/version.h>
#include <sys/system_properties.h>
#include <cstdlib>

os::version::OSVersion os::version::GetOSVersion()
{
    char sdk[PROP_VALUE_MAX] = {};
    const int length = __system_property_get("ro.build.version.sdk", sdk);
    return { length > 0 ? static_cast<uint32_t>(std::strtoul(sdk, nullptr, 10)) : 0, 0, 0 };
}
