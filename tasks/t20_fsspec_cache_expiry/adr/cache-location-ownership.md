# Mutate only the writable cache location

When `cache_storage` lists multiple locations, cache reads may use any of
them. Only the final location is writable. Preserve the earlier locations
when removing cache entries, even if the current process has permission to
write there.
