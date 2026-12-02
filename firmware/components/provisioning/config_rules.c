#include "config_rules.h"

#include <string.h>

static size_t bounded_length(const char *text, size_t limit)
{
    size_t length = 0;                         // Bytes before the NUL, stopping past the limit.
    while (text[length] && length <= limit)
        ++length;
    return length;
}

bool config_valid_ssid(const char *ssid)
{
    size_t length = ssid ? bounded_length(ssid, CONFIG_SSID_MAX) : 0;
    return length >= 1 && length <= CONFIG_SSID_MAX;
}

bool config_valid_password(const char *password)
{
    size_t length = password ? bounded_length(password, CONFIG_PASSWORD_MAX) : 0;
    return length >= CONFIG_PASSWORD_MIN && length <= CONFIG_PASSWORD_MAX;
}

bool config_valid_backend_url(const char *url, bool allow_http)
{
    if (url == NULL)
        return false;
    size_t length = bounded_length(url, CONFIG_URL_MAX);
    size_t scheme = strncmp(url, "https://", 8) == 0 ? 8u
                  : (allow_http && strncmp(url, "http://", 7) == 0 ? 7u : 0u); // Scheme length.
    if (scheme == 0 || length > CONFIG_URL_MAX || length <= scheme || url[length - 1] == '/')
        return false;
    for (size_t i = scheme; i < length; ++i) {
        unsigned char c = (unsigned char)url[i]; // One URL character.
        if (c <= 0x20 || c >= 0x7F || c == '"' || c == '\\' || c == '?' || c == '#')
            return false;
    }
    return url[scheme] != '/' && url[scheme] != ':'; // A host must follow the scheme.
}

bool config_valid_token(const char *token)
{
    size_t length = token ? bounded_length(token, CONFIG_TOKEN_MAX) : 0;
    if (length < CONFIG_TOKEN_MIN || length > CONFIG_TOKEN_MAX)
        return false;
    for (size_t i = 0; i < length; ++i)
        if ((unsigned char)token[i] <= 0x20 || (unsigned char)token[i] >= 0x7F || token[i] == '"')
            return false;
    return true;
}

bool config_valid_room_id(const char *room_id)
{
    size_t length = room_id ? bounded_length(room_id, CONFIG_ROOM_ID_MAX) : 0;
    if (length < 1 || length > CONFIG_ROOM_ID_MAX)
        return false;
    for (size_t i = 0; i < length; ++i) {
        char c = room_id[i];                   // One identifier character.
        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
              c == '.' || c == '_' || c == '-'))
            return false;
    }
    return true;
}

bool config_valid_room_name(const char *room_name)
{
    size_t length = room_name ? bounded_length(room_name, CONFIG_ROOM_NAME_MAX) : 0;
    if (length < 1 || length > CONFIG_ROOM_NAME_MAX)
        return false;
    for (size_t i = 0; i < length; ++i)
        if ((unsigned char)room_name[i] < 0x20 || room_name[i] == 0x7F)
            return false;
    return true;
}

bool config_valid_heartbeat(uint16_t seconds)
{
    return seconds >= CONFIG_HEARTBEAT_MIN_S && seconds <= CONFIG_HEARTBEAT_MAX_S;
}

uint32_t config_next_boot_count(bool stored, uint32_t previous, uint32_t random)
{
    const uint32_t limit = 0x7FFFFFFFu;        // Largest counter.
    return stored && previous < limit ? previous + 1 : random % limit + 1;
}
