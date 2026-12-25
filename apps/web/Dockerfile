FROM node:26-alpine

WORKDIR /app
RUN chown node:node /app
# Sem root: o usuário node já vem na imagem.
USER node
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci

COPY --chown=node:node . .
EXPOSE 5173
CMD ["npm", "run", "dev"]
