# Segurança e privacidade

Natal Glyph Studio é uma ferramenta criativa local. O editor é servido em `127.0.0.1` e o renderizador Python não envia cenas, configurações ou arquivos para serviços remotos.

- Nenhuma credencial, chave de API ou conta externa é necessária.
- O editor web pode guardar preferências de interface no armazenamento local do navegador deste dispositivo.
- JSON importado é tratado como dado de configuração. Não importe arquivos de origem desconhecida sem revisar o conteúdo.
- FFmpeg é executado pelo Python como subprocesso com argumentos separados; caminhos de saída não são interpolados em um comando shell.
- Não exponha o servidor local à rede pública alterando o endereço de bind sem compreender os riscos.
- Relate vulnerabilidades ao mantenedor antes de divulgação pública.
