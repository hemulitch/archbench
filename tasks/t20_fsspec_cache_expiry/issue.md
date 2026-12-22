# Clear old files from SimpleCache

Add age-based cleanup to `SimpleCacheFileSystem.clear_expired_cache`. Its
`expiry_time` argument is a required non-negative age in seconds. Use each
local cache file's modification time to decide whether it is older than that
age. Keep newer files, leave the cache directory available for continued use,
and tolerate a file disappearing during cleanup.
