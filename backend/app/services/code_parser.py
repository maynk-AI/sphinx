import threading

from tree_sitter_language_pack import Pack , detect_language_from_path

_local = threading.local()


def get_pack():
    if not hasattr(_local, "pack"):
        _local.pack = Pack.new()
    return _local.pack

def parse_source_file(
    file_path:str,
    content:str
) -> dict:

    language = detect_language_from_path(file_path)

    if language is None:
        return {
            "path" : file_path,
            "language" : None,
            "nodes" : [],
            "has_errors":False
        }

    parser = get_pack().parser(language)

    source_bytes = content.encode("utf-8")

    tree = parser.parse(source_bytes)

    root = tree.root_node

    nodes = []

    for i in range(root.named_child_count):
        node = root.named_child(i)

        node_content = source_bytes[
            node.start_byte:node.end_byte
        ].decode("utf-8")

        nodes.append({
            "type": node.type,
            "content": node_content,
        })

    return {
        "path":file_path,
        "language":language,
        "nodes":nodes,
        "has_errors":root.has_error
    }
