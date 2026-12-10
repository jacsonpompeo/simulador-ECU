# Guia de uso – Simulador de ECU (ESP32 + tela touch)

Gera, na bancada, os sinais que a ECU espera receber do motor:

- **Rotação (CKP)**: roda fônica **60-2** ou **36-1**, de 30 a 12.000 rpm, com varredura automática.
- **Fase (CMP)**: um pulso a cada 2 voltas, com posição ajustável.
- **TPS** (0 a 100 %), **MAP** (kPa), **temperatura do motor** (°C) e **sonda lambda** (mV, fixa ou oscilando rico/pobre).
- **CAN / OBD-II**: lê da ECU, como um scanner, o que ela está "enxergando" (rotação, TPS, MAP, temperatura, sonda e tensão da bateria), para comparar com o que está sendo simulado.

A interface principal é a **tela touch 2.8"**. Há também um painel web opcional pelo Wi-Fi.

Arquivos:

- `src/config.h` – pinos, Wi-Fi e curvas dos sensores (o que você mais vai editar)
- `src/main.cpp` – gerador da roda fônica e das saídas analógicas
- `src/ui.h` – telas e botões touch
- `src/can_obd.h` – leitura OBD-II pela rede CAN
- `src/web_page.h` – painel web
- `ESQUEMA.md` – ligação elétrica, lista de material e proteção

## 1. Gravar o firmware

1. Instale o **VS Code** e a extensão **PlatformIO IDE**.
2. Abra esta pasta (`ecu-simulador`) no VS Code (Arquivo > Abrir pasta).
3. Ligue o ESP32 no USB e clique na seta **Upload** na barra azul de baixo.
   O PlatformIO baixa sozinho a plataforma ESP32 e a biblioteca da tela (TFT_eSPI) na primeira vez.
4. Para ver as mensagens: botão **Serial Monitor** (115200).

## 2. Primeira vez: calibrar o toque

No primeiro boot a tela pede para tocar nas pontas de 4 setas. A calibração fica salva.
Para refazer: aba **AJUSTES > CALIBRAR TOQUE**, ou ligue o ESP32 com o dedo na tela.

## 3. Usando a tela

**Aba MOTOR**

- **LIGAR / PARAR**: liga e desliga os sinais de rotação e fase.
- **−1000 / −100 / +100 / +1000**: ajusta a rotação. Segure o dedo para repetir (depois de 2 s acelera 10x).
- **RODA**: alterna entre 60-2 e 36-1.
- **VARRER**: sobe e desce a rotação sozinha entre o mínimo e o máximo (ajustados na aba AJUSTES), a 1000 rpm/s.

**Aba SENSORES**

- Botões **−** e **+** para TPS (%), MAP (kPa), temperatura (°C) e sonda (mV). Cada linha mostra a tensão que está saindo.
- **OSC**: faz a sonda alternar entre 800 mV (rico) e 150 mV (pobre) a 1 Hz, para testar malha fechada.

**Aba AJUSTES**

- **FASE ON/OFF**: liga/desliga o sinal de fase.
- **INV CKP / INV CMP**: inverte o sinal (use se a ECU não sincronizar).
- **Fase em X graus**: posição do pulso de fase, contada a partir do 1º dente depois da falha (0 a 714°, passo de 6°).
- **Varrer min / max**: limites da varredura.

**Aba CAN**

- Tabela com o valor **SIMULADO** ao lado do valor **LIDO NA ECU** via OBD-II. Em verde: resposta recente; `--`: a ECU não respondeu aquele dado.
- **CAN ON/OFF** liga/desliga a leitura; **500/250 kbps** troca a velocidade (a maioria das ECUs OBD-II usa 500).
- O status mostra "ECU respondendo" ou "sem resposta". Se ficar sem resposta: confira CAN-H/CAN-L invertidos, a terminação de 120 Ω (ver `ESQUEMA.md`), a velocidade e se a ECU está com pós-chave ligado.
- Útil para conferir se a ECU está lendo o sinal certo. Exemplo: simulando 3000 rpm, ela deve informar cerca de 3000. Se a ECU não sincronizar a roda fônica, informa 0.

## 4. Painel web (opcional)

Com `ENABLE_WEB 1` em `config.h`, conecte o celular na rede **ECU-SIM** (senha `ecusim123`) e abra **http://192.168.4.1**. Tela e painel controlam os mesmos valores. Para desligar o Wi-Fi, use `ENABLE_WEB 0`. O painel também mostra os dados lidos pela CAN.

## 5. Ajustes para a sua ECU (`src/config.h`)

- `TPS_V_0PCT` / `TPS_V_100PCT`: tensão do TPS fechado e aberto.
- `MAP_KPA_LOW/HIGH` e `MAP_V_LOW/HIGH`: dois pontos da curva do sensor MAP.
- `CLT_R_REF`, `CLT_T_REF`, `CLT_BETA`, `CLT_R_PULLUP`: curva do sensor de temperatura e pull-up da ECU.
- `GAIN_*`: ganho do circuito de saída. Se a tensão medida no multímetro ficar diferente da mostrada na tela, ajuste o ganho (ex.: mostra 4,50 V e mede 4,40 V → `GAIN_TPS = 1.5 * 4.40 / 4.50`).

## 6. Como funciona a roda fônica

Um timer de hardware (resolução de 0,1 µs) gera um ciclo completo de 720° (2 voltas). Cada dente ocupa metade do tempo em nível alto e metade em nível baixo; os dentes que faltam ficam em nível baixo. O dente 0 é o primeiro depois da falha. A mudança de rotação é aplicada dentro da própria interrupção, então o sinal não "engasga" durante a varredura.

## 7. Limitações desta primeira versão

- O sinal de rotação é onda quadrada (tipo Hall). Para ECUs com sensor indutivo, veja a dica em `ESQUEMA.md`; algumas ECUs exigem sinal senoidal.
- DACs do ESP32 têm 8 bits (passos de ~20 mV na saída de 5 V) e um pequeno erro de offset; confira com multímetro e ajuste os `GAIN_*`.
- As configurações voltam ao padrão quando o ESP32 é desligado (só a calibração do toque fica salva).
- A parte CAN só lê dados ao vivo (modo 01, mensagens de um quadro). Ainda não lê códigos de falha (DTC) nem VIN, que precisam de mensagens de vários quadros (ISO-TP). O exemplo do artigo faz isso e pode ser a próxima etapa.
- Só para ECUs com OBD-II em CAN (11 bits). ECUs com K-Line/KWP (comuns em carros mais antigos) não respondem.
- Próximas etapas possíveis: DTC/VIN via CAN, mais padrões de roda fônica, perfis salvos.
