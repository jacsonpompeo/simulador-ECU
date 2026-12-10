# Guia de uso – Simulador de ECU (ESP32 + tela touch)

Gera, na bancada, os sinais que a ECU espera receber do motor:

- **Rotação (CKP)**: roda fônica **60-2** ou **36-1**, de 30 a 12.000 rpm, com varredura automática.
- **Fase (CMP)**: um pulso a cada 2 voltas, com posição ajustável.
- **TPS** (0 a 100 %), **MAP** (kPa), **temperatura do motor** (°C) e **sonda lambda** (mV, fixa ou oscilando rico/pobre).
- **OBD-II (CAN ou linha K)**: lê da ECU, como um scanner, o que ela está "enxergando" (rotação, TPS, MAP, temperatura, sonda e tensão da bateria), para comparar com o que está sendo simulado.

A interface principal é a **tela touch 2.8"**. Há também um painel web opcional pelo Wi-Fi.

Arquivos:

- `src/config.h` – pinos, Wi-Fi e curvas dos sensores (o que você mais vai editar)
- `src/main.cpp` – gerador da roda fônica e das saídas analógicas
- `src/ui.h` – telas e botões touch
- `src/obd.h` – escolhe o barramento (CAN ou linha K) e liga/desliga a leitura
- `src/obd_common.h` – tabela de PIDs comum aos dois barramentos
- `src/can_obd.h` – leitura OBD-II pela rede CAN
- `src/kline_obd.h` – leitura OBD-II pela linha K (ISO 9141-2 / KWP2000)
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

**Aba OBD**

- Tabela com o valor **SIMULADO** ao lado do valor **LIDO NA ECU** via OBD-II. Em verde: resposta recente; `--`: a ECU não respondeu aquele dado.
- **ON/OFF** liga/desliga a leitura.
- **CAN / LINHA K** escolhe o barramento. Carros mais novos usam CAN; muitos nacionais mais antigos usam a linha K (pino 7 do OBD).
- O terceiro botão muda a opção do barramento: no CAN, **500/250 kbps** (a maioria usa 500); na linha K, o protocolo **AUTO / 9141-2 / KWP 5bd / KWP rap** (comece em AUTO).
- O status mostra "ECU OK", "iniciando" (linha K fazendo o init, uns 2,5 s) ou "sem resposta".
- Sem resposta no CAN: confira CAN-H/CAN-L invertidos, a terminação de 120 Ω (ver `ESQUEMA.md`), a velocidade e se a ECU está com pós-chave ligado.
- Sem resposta na linha K: confira o fio no pino 7, o jumper JP4 (pull-up 510 Ω) fechado, os 12 V chegando no L9637D e o pós-chave. Se a ECU for conhecida, escolha o protocolo certo em vez de AUTO.

**Aba E/S (relés e potenciômetros)**

- **POS-CHAVE 15**: liga o relé K1, que coloca +12 V no borne **15** da placa. Ligue esse borne na entrada de pós-chave (linha 15) da ECU para "ligar a chave" pela tela.
- **AUX**: liga o relé K2, um contato seco (borne **NA / C / NF**) para uma carga externa, como bomba, ventoinha ou lâmpada de teste. O relé aguenta 10 A, mas as trilhas da placa foram feitas para uns 3 A.
- Os dois relés começam **desligados** sempre que o simulador liga.
- **POTENCIOM.: ON/OFF**: com ON, os três potenciômetros da placa mandam na **rotação** (0 a 8000 rpm; no começo do curso o motor fica parado), na **TPS** (0 a 100 %) e no **MAP** (20 a 105 kPa). Os botões da tela e do painel web para esses três valores ficam sem efeito enquanto estiver em ON. Com OFF, vale a tela/web.
- A linha "POT" mostra o que cada potenciômetro está marcando, mesmo com ele desligado, para você posicionar antes de ligar.
- Útil para conferir se a ECU está lendo o sinal certo. Exemplo: simulando 3000 rpm, ela deve informar cerca de 3000. Se a ECU não sincronizar a roda fônica, informa 0.

## 4. Painel web (opcional)

Com `ENABLE_WEB 1` em `config.h`, conecte o celular na rede **ECU-SIM** (senha `ecusim123`) e abra **http://192.168.4.1**. Tela e painel controlam os mesmos valores. Para desligar o Wi-Fi, use `ENABLE_WEB 0`. O painel também mostra os dados lidos por OBD (CAN ou linha K) e permite trocar o barramento e o protocolo.

Faixas e pinos dos potenciômetros e dos relés ficam em `src/config.h` (`POT_RPM_MAX`, `POT_MAP_MIN`, `POT_MAP_MAX`, `PIN_RELAY_15`...).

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
- OBD-II em CAN (11 bits) e na linha K (ISO 9141-2 e KWP2000, init de 5 baud ou rápido). ECUs com protocolos de fábrica fora do OBD-II (por exemplo diagnóstico próprio do fabricante em 4800 bps) não respondem.
- A linha K também só lê dados ao vivo (modo 01). DTC pela linha K é a próxima etapa natural.
- Próximas etapas possíveis: DTC/VIN via CAN e linha K, mais padrões de roda fônica, perfis salvos.
