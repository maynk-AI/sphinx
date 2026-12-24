
def chunk_parsed_file(
    parsed_file:dict,
    max_chars:int = 4000,
) -> list[dict]:

    chunks = []
    current_nodes = []
    current_size = 0

    for node in parsed_file["nodes"]:

        node_content = node["content"]

        if current_nodes and current_size + len(node_content) > max_chars:
            chunks.append({
                "content":"\n\n".join(
                    item["content"] for item in current_nodes
                ),
                "node_types":[
                    item["type"] for item in current_nodes
                ]
            })

            current_nodes = []
            current_size = 0

        current_nodes.append(node)
        current_size += len(node_content)

    if current_nodes:
        chunks.append({
            "content":"\n\n".join(
                item["content"] for item in current_nodes
            ),
            "node_types":[
                item["type"] for item in current_nodes
            ]
        })

    for index , chunk in enumerate(chunks):
        chunk.update({
            "path":parsed_file["path"],
            "language":parsed_file["language"],
            "chunk_index":index,
            "has_errors":parsed_file['has_errors']
        })

    return chunks