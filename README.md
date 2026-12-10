# Simulador de ECU com ESP32

> ## 🚧 Projeto em desenvolvimento
>
> Este projeto **ainda não está pronto**. Ele está sendo compartilhado cedo para que colegas possam acompanhar, aprender e ajudar.
>
> - O firmware foi escrito, mas **ainda não foi compilado nem gravado em um ESP32 real**. Só a sintaxe foi verificada.
> - A placa (PCB) foi desenhada e passou na checagem do KiCad, mas **ainda não foi fabricada nem montada**.
> - **Nada foi testado em bancada com uma ECU de verdade.**
>
> Espere encontrar erros. Se você montar, compilar ou testar alguma parte, abra uma *issue* contando o resultado, mesmo que tenha dado tudo certo.

---

## O que é

A ECU (módulo de injeção) decide quanto combustível injetar e quando dar a faísca a partir dos **sensores do motor**. Para testar ou consertar um módulo na bancada, sem o carro, é preciso "enganar" a ECU com sinais que imitam o motor funcionando.

Este simulador faz isso com um **ESP32** e uma **tela touch**:

| Sinal | O que imita | Como é gerado |
|---|---|---|
| CKP (rotação) | Roda fônica **60-2** ou **36-1**, de 30 a 12.000 rpm, com varredura automática | Timer de hardware do ESP32 |
| CMP (fase) | Sensor de fase do comando, posição ajustável | Timer de hardware |
| TPS | Posição da borboleta, 0 a 100 % (0,5 a 4,5 V) | DAC + amplificador |
| MAP | Pressão do coletor, em kPa | DAC + amplificador |
| Temperatura | Sensor NTC do motor, em °C | PWM filtrado + amplificador |
| Sonda lambda | 0 a 1 V, fixa ou oscilando rico/pobre | PWM filtrado |
| OBD-II por CAN | **Lê** da ECU o que ela está "vendo" (rpm, TPS, MAP, temperatura, sonda, bateria) | Controlador CAN do ESP32 + SN65HVD230 |
| Relés | **Liga** o pós-chave (15) da ECU e uma carga auxiliar pela tela | 2 relés 12 V com transistor |
| Potenciômetros | Controle **físico** de rotação, TPS e MAP, sem precisar da tela | 3 potenciômetros no ADC do ESP32 |
| OBD-II por linha K | Mesma leitura em carros com ISO 9141-2 ou KWP2000 (muitos nacionais mais antigos), pino 7 do OBD | UART do ESP32 + L9637D |

Com a leitura OBD-II dá para comparar, na própria tela, o valor **simulado** com o valor **lido pela ECU**. Exemplo: simulando 3000 rpm, a ECU deve informar cerca de 3000. Se informar 0, ela não está sincronizando a roda fônica.

Há também um **painel web** opcional: o ESP32 cria uma rede Wi-Fi e você controla tudo pelo celular.

## Situação de cada parte

| Parte | Situação |
|---|---|
| Firmware (roda fônica, sensores, tela, web, CAN, linha K, relés, potenciômetros) | ✍️ Escrito, sintaxe verificada, **não compilado**. Lógica da linha K testada no PC com uma ECU simulada |
| Esquema para montar em protoboard (`ESQUEMA.md`) | ✍️ Escrito, **não montado** |
| PCB (`pcb/`) | ✍️ Desenhada no KiCad, DRC sem erros, **não fabricada** |
| Teste com ECU real | ❌ Ainda não feito |

## Como funciona (visão geral)

```
                ┌──────────────────────────┐
 Tela touch ◄──►│                          │──► CKP / CMP ──► transistor ─────────► ECU
 2.8" ILI9341   │         ESP32            │──► TPS / MAP (DAC) ──► LM324 x1,5 ──► ECU
                │   (DevKit V1, 30 pinos)  │──► Temp (PWM+RC) ───► LM324 x1,5 ──► ECU
 Celular ◄─Wi-Fi│                          │──► Sonda (PWM+RC) ──► LM324 buffer ──► ECU
                │                          │◄─► CAN ◄─► SN65HVD230 ◄─────────────► ECU (OBD-II, pinos 6/14)
                │                          │◄─► UART ◄─► L9637D ◄────────────────► ECU (linha K, pino 7)
                └──────────────────────────┘
                     ▲
          Fonte 12 V ┴─► 5 V para o ESP32, 12 V para o LM324 e para a ECU
```

O ESP32 trabalha com 3,3 V. Os amplificadores (LM324) levam os sinais analógicos à faixa de 0 a 5 V que a ECU espera, e os transistores fazem as saídas de rotação e fase funcionarem como um sensor Hall.

## Estrutura das pastas

```
ecu-simulador/
├── README.md          ← você está aqui
├── USO.md             ← guia de uso das telas e ajustes
├── ESQUEMA.md         ← ligações para montar em protoboard
├── platformio.ini     ← configuração do projeto (placa, bibliotecas, pinos da tela)
├── src/
│   ├── config.h       ← pinos e curvas dos sensores (o arquivo que você mais vai editar)
│   ├── main.cpp       ← geração da roda fônica e das saídas analógicas
│   ├── ui.h           ← telas e botões touch
│   ├── obd.h          ← escolhe CAN ou linha K para a leitura OBD-II
│   ├── obd_common.h   ← tabela de PIDs comum
│   ├── can_obd.h      ← leitura OBD-II pela rede CAN
│   ├── kline_obd.h    ← leitura OBD-II pela linha K (ISO 9141-2 / KWP2000)
│   └── web_page.h     ← painel web
├── pcb/               ← placa em KiCad, gerbers, lista de material (ver pcb/README.md)
├── LICENSE            ← licença MIT (código)
└── pcb/LICENSE        ← licença CERN-OHL-P v2 (hardware)
```

## Material principal

- ESP32 DevKit V1 (ESP32-WROOM-32). Precisa ser o ESP32 "clássico": S2, S3 e C3 não têm os DACs usados.
- Tela 2.8" SPI ILI9341 320x240 com touch XPT2046.
- LM324, 4 transistores BC337, transceptor CAN SN65HVD230, transceptor de linha K L9637D, 2 relés 12 V, 3 potenciômetros de 10 kΩ, resistores, capacitores, diodos e zeners.
- Fonte de bancada 12 V, de preferência **com limite de corrente**.

A lista completa está no [ESQUEMA.md](ESQUEMA.md) (protoboard) e em [`pcb/out/BOM_completa.csv`](pcb/out/BOM_completa.csv) (placa).

## Passo a passo para iniciantes

### 1. Preparar o computador

1. Instale o [VS Code](https://code.visualstudio.com/).
2. No VS Code, abra **Extensões** (ícone de quadradinhos na lateral), procure **PlatformIO IDE** e instale. Na primeira vez ele demora alguns minutos para configurar.
3. Se o Windows não reconhecer o ESP32 no USB, instale o driver do chip USB da sua placa (CP210x ou CH340, vem escrito no chip perto do conector).

### 2. Baixar e abrir o projeto

1. Baixe este repositório (botão verde **Code > Download ZIP**) e descompacte.
2. No VS Code: **Arquivo > Abrir pasta** e escolha a pasta `ecu-simulador`.
3. O PlatformIO baixa sozinho a plataforma do ESP32 e a biblioteca da tela (TFT_eSPI).

### 3. Compilar (antes de ligar qualquer coisa)

Clique no **✓ (Build)** na barra azul de baixo. Se aparecer `SUCCESS`, o código compilou.
Como o projeto ainda não foi compilado por ninguém, **é possível que apareçam erros aqui**. Copie a mensagem e abra uma *issue*.

### 4. Gravar no ESP32

1. Ligue o ESP32 no USB (sem nada mais ligado nele, na primeira vez).
2. Clique na **→ (Upload)**. Se travar em "Connecting...", segure o botão **BOOT** da placa até começar a gravar.
3. Clique no **🔌 (Serial Monitor)** para ver as mensagens (115200).

### 5. Montar o circuito

- **Protoboard:** siga o [ESQUEMA.md](ESQUEMA.md).
- **Placa (PCB):** siga o [pcb/README.md](pcb/README.md).

### 6. Testar sem a ECU

1. Ligue só o simulador. Na primeira vez a tela pede para **calibrar o toque**: toque nas pontas das setas.
2. Com um **multímetro**, confira cada saída enquanto muda os valores na tela: TPS, MAP e temperatura devem ficar entre 0 e 5 V e a sonda entre 0 e 1 V.
3. Se tiver osciloscópio, confira a roda fônica: 58 pulsos e um espaço (60-2), ou 35 pulsos e um espaço (36-1).

### 7. Ligar na ECU

1. Consulte o **diagrama elétrico da sua ECU** para saber qual pino é cada sensor.
2. Ligue o GND do simulador no GND da ECU **antes** dos sinais.
3. Comece com rotação baixa (800 a 1000 rpm) e veja na aba **OBD** se a ECU informa a rotação. Escolha **CAN** ou **LINHA K** conforme a ECU (na dúvida, teste os dois; na linha K comece em AUTO).

O [USO.md](USO.md) explica cada tela e botão em detalhe.

## ⚠️ Avisos de segurança

- **Use fonte com limite de corrente** (comece com cerca de 1 A). Um curto aparece como queda de tensão e não como fumaça.
- **GND comum** entre fonte, simulador e ECU. Sem isso os sinais ficam errados e podem danificar entradas.
- **Nunca ligue +12 V em uma saída de sinal** do simulador nem em uma entrada de sensor da ECU. Confira duas vezes antes de energizar.
- **Não ligue o simulador na referência de 5 V da ECU.** O simulador só injeta o sinal.
- **ESD:** ECUs são sensíveis a eletricidade estática. Toque em algo aterrado antes de manusear.
- **Uso em bancada.** Não ligue o simulador em um carro em funcionamento. A parte OBD (CAN e linha K) só lê dados, mas qualquer equipamento na rede do veículo pode causar falhas se estiver mal ligado.
- Este é um projeto educacional e **sem garantia** (veja as licenças). Você é responsável pelo que montar e ligar.

## Glossário rápido

| Termo | Significado |
|---|---|
| **ECU** | Módulo de injeção/ignição do motor |
| **CKP** | Sensor de rotação do virabrequim |
| **CMP** | Sensor de fase do comando de válvulas, que diz em qual tempo o motor está |
| **Roda fônica 60-2** | Roda com 60 posições de dente e 2 faltando, que marcam o ponto de referência. A 36-1 tem 36 posições e 1 faltando |
| **TPS** | Sensor de posição da borboleta |
| **MAP** | Sensor de pressão absoluta do coletor (kPa) |
| **NTC** | Sensor de temperatura cuja resistência cai quando esquenta |
| **Sonda lambda** | Mede o oxigênio no escapamento: cerca de 0,8 V é rico e 0,15 V é pobre |
| **CAN** | Rede de comunicação entre módulos do carro (fios CAN-H e CAN-L) |
| **Linha K** | Fio único de diagnóstico (pino 7 do OBD) usado pelos protocolos ISO 9141-2 e KWP2000, comum em carros mais antigos |
| **OBD-II / PID** | Padrão de diagnóstico. Cada dado (rpm, temperatura…) tem um código chamado PID |
| **DAC** | Conversor que gera uma tensão analógica a partir de um número |
| **PWM** | Sinal liga/desliga rápido que, filtrado, vira uma tensão média |

## Problemas comuns

| Problema | O que verificar |
|---|---|
| Erro ao compilar | Copie a mensagem e abra uma *issue*. Confira se a placa escolhida é `esp32dev` |
| Tela branca | Fios da tela (CS 15, DC 2, RST 4, MOSI 23, SCK 18) e alimentação 3,3 V |
| Toque no lugar errado | Aba AJUSTES > **CALIBRAR TOQUE** |
| ECU não sincroniza a rotação | Teste **INV CKP**, troque 60-2/36-1, confira o pull-up (jumper JP1 na placa) |
| CAN "sem resposta" | CAN-H/CAN-L invertidos, terminação de 120 Ω, velocidade 500/250 kbps, pós-chave da ECU ligado |
| Linha K "sem resposta" | Fio no pino 7, jumper JP4 (pull-up 510 Ω) fechado, 12 V no L9637D, pós-chave ligado, testar outro protocolo |
| Tensão medida diferente da mostrada | Ajuste os valores `GAIN_*` em `src/config.h` (explicado no USO.md) |

## Próximos passos

- [ ] Compilar e gravar em um ESP32 real
- [ ] Montar em protoboard e medir todas as saídas
- [ ] Testar com uma ECU real (60-2 e 36-1)
- [ ] Fabricar e montar a PCB
- [ ] Ler códigos de falha (DTC) e VIN pela CAN (ISO-TP) e pela linha K
- [ ] Testar a linha K com ECUs nacionais reais (ISO 9141-2 e KWP2000)
- [ ] Mais padrões de roda fônica e perfis salvos
- [ ] Opção de sinal de rotação para sensor indutivo (VR)

## Como contribuir

Toda ajuda vale, principalmente de quem está começando:

- **Testou algo?** Abra uma *issue* dizendo o que montou, qual ECU usou e o que aconteceu. Fotos e medições ajudam muito.
- **Achou um erro?** Abra uma *issue* com a mensagem de erro ou uma foto.
- **Quer corrigir?** Faça um *fork*, altere e envie um *pull request* explicando a mudança.
- **Dúvidas** também podem virar *issue*. Se você ficou com dúvida, outra pessoa provavelmente também ficou.

## Créditos

- A parte CAN/OBD-II foi baseada no artigo [DIY ESP32 CAN Bus OBD-II Scanner with BLE Android App](https://how2electronics.com/diy-esp32-can-bus-obd-ii-scanner-with-ble-android-app/), do **How2Electronics**. O artigo usa o controlador TWAI do ESP32 com transceptor SN65HVD23x, pedidos no ID 0x7DF e respostas em 0x7E8–0x7EF.
- Biblioteca de tela [TFT_eSPI](https://github.com/Bodmer/TFT_eSPI), de Bodmer.
- [Arduino-ESP32](https://github.com/espressif/arduino-esp32) e ESP-IDF, da Espressif.
- PCB feita com [KiCad](https://www.kicad.org/) e roteada com [Freerouting](https://github.com/freerouting/freerouting).

## Licenças

- **Código** (firmware em `src/`, `platformio.ini`, scripts em `pcb/scripts/`) e documentação: **[MIT](LICENSE)**.
- **Hardware** (esquemático, placa, gerbers e demais arquivos de projeto em `pcb/`, exceto `pcb/scripts/`): **[CERN-OHL-P v2](pcb/LICENSE)**, a licença aberta permissiva do CERN para hardware.

As duas permitem usar, modificar, fabricar e vender, desde que o aviso de licença seja mantido. Ambas são fornecidas **sem garantia**.
