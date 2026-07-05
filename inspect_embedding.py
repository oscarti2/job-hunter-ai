import numpy as np

emb = np.load('src/cv_embedding.npy')
print('Dimensiones:', emb.shape)
print('Primeros 10 valores:', emb[:10])
print('Min:', emb.min())
print('Max:', emb.max())