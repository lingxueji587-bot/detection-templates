import "hash"

rule {{rule_name}}
{
    meta:
        description = "{{description}}"
        author = "{{author}}"
    condition:
        uint32(0) == 0x00905a4d and filesize < {{max_size_mb}}MB and hash.sha256(0, filesize) == "{{sha256}}"
}
