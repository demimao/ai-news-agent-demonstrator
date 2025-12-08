from clustering.embeddings import encode

texts = [
    "This is a short test document.",
    "This is another text that is slightly longer and used to verify the embedding function."
]

emb = encode(texts)
print("Shape:", emb.shape)
print(emb)
