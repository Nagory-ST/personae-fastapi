# Personae — image frontend. Multi-étapes : l'image finale ne contient ni
# sources TypeScript ni node_modules de développement.
FROM node:20-slim AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci --no-audit --no-fund

FROM node:20-slim AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npx next build

FROM node:20-slim AS runtime
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3001 \
    HOSTNAME=0.0.0.0

# `output: standalone` produit un serveur autonome : on ne copie que lui, plus
# les fichiers statiques. Ni sources, ni dépendances de build.
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public

RUN useradd --create-home --uid 1001 personae && chown -R personae:personae /app
USER personae

EXPOSE 3001

# Le healthcheck interroge une VRAIE page et vérifie qu'elle contient un
# marqueur (P-HTTP) : un serveur qui répond 200 avec un corps vide n'est pas
# un front qui fonctionne — c'est le piège qui a coûté cher sur le Site NSG.
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
    CMD node -e "require('http').get({host:'127.0.0.1',port:3001,path:'/'},r=>{let d='';r.on('data',c=>d+=c);r.on('end',()=>process.exit(r.statusCode===200&&d.includes('Personae')?0:1))}).on('error',()=>process.exit(1))"

CMD ["node", "server.js"]
