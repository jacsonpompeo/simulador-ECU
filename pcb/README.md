# PCB do Simulador de ECU com ESP32 (v1.1)

Placa de 2 camadas, **110 x 120 mm**, componentes PTH (fáceis de soldar à mão) e dois SMD em SOIC-8 (SN65HVD230 do CAN e L9637D da linha K).
Projeto feito em KiCad (formato 7.0; abre no KiCad 8 e 9, que convertem o arquivo ao salvar).

![frente](out/placa_frente.png)

## Arquivos

| Arquivo | O que é |
|---|---|
| `ecu-simulador-pcb.kicad_pro / .kicad_sch / .kicad_pcb` | Projeto KiCad (esquemático + placa) |
| `lib/` | Símbolos próprios (ESP32 DevKit V1 30 pinos e L9637D) e footprint do ESP32 |
| `out/gerbers/` e `out/gerbers_jlcpcb.zip` | Gerbers + furação (Excellon), prontos para JLCPCB/PCBWay |
| `out/BOM_completa.csv` | Lista de material com peça sugerida |
| `out/BOM_JLCPCB.csv`, `out/CPL_JLCPCB.csv` | BOM e posições no formato da montagem JLCPCB (coluna LCSC em branco) |
| `out/esquematico.pdf` | Esquemático |
| `out/montagem.png` | Mapa de montagem (serigrafia) |
| `scripts/` | Scripts que geraram tudo a partir de `design.py` |

## Como encomendar (JLCPCB ou PCBWay)

1. Envie `out/gerbers_jlcpcb.zip`.
2. Opções: 2 camadas, 1,6 mm, cobre 1 oz, acabamento HASL (com ou sem chumbo), qualquer cor de máscara.
3. Regras usadas no projeto (dentro do padrão barato das duas fábricas): trilha mín. 0,3 mm (alimentação 0,8 mm), folga 0,2 mm, via 0,8/0,4 mm, furo mín. 0,4 mm.
4. Montagem pela fábrica é opcional. A BOM/CPL estão no formato da JLCPCB, mas **a coluna "LCSC Part #" precisa ser preenchida** (não consegui consultar o catálogo). Como quase tudo é PTH, soldar em casa sai mais barato.

## Montagem e configuração

- **ESP32**: solde 2 barras fêmea 1x15 e encaixe o DevKit com a USB virada para a borda da placa.
  **Meça a sua placa antes:** o footprint é para o DOIT DevKit V1 de **30 pinos com fileiras a 25,4 mm** e pinagem EN/VP/VN/34/35/32/33/25/26/27/14/12/13/GND/VIN de um lado e 23/22/TX0/RX0/21/19/18/5/17/16/4/2/15/GND/3V3 do outro. Existem clones com fileiras a 22,86 mm ou de 38 pinos, que **não** servem.
- **Tela**: cabo de 14 vias de J3 até o módulo 2.8" (mesma ordem de pinos do módulo: VCC, GND, CS, RESET, DC, MOSI, SCK, LED, MISO, T_CLK, T_CS, T_DIN, T_DO, T_IRQ).
- **JP1 (CKP) / JP2 (CMP)**: jumper 1-2 = pull-up de 5 V, 2-3 = pull-up de 12 V, sem jumper = sem pull-up (ECU com pull-up interno).
- **JP3**: fechado liga a terminação CAN de 120 Ω (ver seção 9 do ESQUEMA.md).
- **JP4**: fechado liga o pull-up de 510 Ω da linha K para 12 V (deixe fechado na bancada; ver seção 10 do ESQUEMA.md).
- **U4 (L9637D)**: transceptor da linha K, SOIC-8. O pino 1 fica do lado da marcação na serigrafia.
- **K1 / J5 (15, GND)**: relé do pós-chave. Fechado, coloca o +12 V da entrada no borne "15" (vai na entrada de pós-chave da ECU).
- **K2 / J6 (NA, C, NF)**: relé auxiliar, contato seco. Trilhas de 1,5 mm (uns 3 A); para mais corrente, use um relé externo.
- **RV1 / RV2 / RV3**: potenciômetros de 9 mm (Alps RK09K ou similar com a mesma furação) para RPM, TPS e MAP. Os eixos ficam para cima, na faixa de cima da placa.
- **U2 (LM324)** em soquete DIP-14. **U1**: RECOM R-78E5.0-1.0 ou conversor "7805 chaveado" compatível (pinos IN, GND, OUT).
- **J2 (ECU)**: CANH, CANL, CKP, CMP, TPS, MAP, CLT, O2, GND, +12V, K (11 vias; o "K" vai no pino 7 do conector OBD). **J1**: entrada 12 V. O +12V da ECU sai direto da entrada (sem passar pelo diodo); use fonte com limite de corrente.
- Ligue primeiro só a placa e confira todas as saídas com multímetro antes de ligar na ECU.

## Diferenças em relação ao ESQUEMA.md (montagem em protoboard)

- Fonte 5 V: conversor de 3 pinos (R-78E5.0-1.0) no lugar do módulo LM2596, porque os módulos LM2596 têm furação diferente entre fabricantes.
- CAN: chip SN65HVD230 soldado direto na placa (SOIC-8), no lugar do módulo azul, pelo mesmo motivo.
- Acrescentados: diodo 1N5819 contra inversão de polaridade, LED de 5 V, resistor 10 kΩ base-emissor nos BC337, pull-up de CKP/CMP selecionável 5 V/12 V por jumper, resistor de 100 Ω na saída da sonda O2, barra de expansão com GPIOs livres (34, 36, 39, 14, 12, 5; 35 e 13 também aparecem como KRX/KTX da linha K).
- Zeners de 5,1 V em DO-35 (BZX79/BZX55, 0,5 W) no lugar do 1N4733 (1 W).
- Pinos do ESP32 e ganhos iguais ao firmware (`src/config.h`).
- v1.1: linha K com L9637D (U4, C10, C11, R23, JP4), GPIO13 (TX) e GPIO35 (RX), borne J2 passou de 10 para 11 vias.
- v1.1: faixa nova de 40 mm em cima da placa (agora 110 x 120 mm) com 2 relés (K1 no GPIO12, K2 no GPIO14) e 3 potenciômetros (GPIO34, 36 e 39). Os furos de fixação de cima foram para os cantos novos. GPIO12/14/34/36/39 continuam também na barra de expansão.

## Verificação

- DRC (KiCad 7.0.11): 0 erros elétricos, 0 pads desconectados. Restam 18 avisos só de serigrafia (textos encostando em contornos perto de U4/JP4/J1/J2/J5/J6, texto "3V3" no pad de J4 e contorno de J1 perto da borda); a fábrica recorta a serigrafia automaticamente.
- ERC: a versão de linha de comando do KiCad 7 não tem ERC. Conferi a netlist exportada do esquemático (todas as nets com 2 ou mais pinos; só ficam sem ligação EN, TX0, RX0, Vref do CAN, LO do L9637D, NF do relé K1 e T_IRQ da tela, de propósito). Rode **Inspecionar > ERC** no KiCad 8/9 ao abrir.
- Roteamento automático com Freerouting 2.1 (v1.0) + planos de GND nas duas faces e vias de costura. As ligações novas da v1.1 (linha K) foram roteadas por `scripts/maze_route.py`, um roteador simples que completa o que falta sobre o roteamento salvo; o Freerouting não foi rodado de novo.
- **Não verificado**: montagem física, encaixe do DevKit (medidas acima), visual 3D, e funcionamento elétrico na bancada.

## Regenerar

`scripts/build.sh` (rodado de dentro de `pcb/`) refaz esquemático, netlist e placa a partir de `scripts/design.py` (precisa de KiCad 7 com Python e Freerouting em `/opt/fr/freerouting.jar`). Com `NOROUTE=1` reaproveita o roteamento salvo em `ecu-simulador-pcb.ses` e completa as ligações que faltarem com `scripts/maze_route.py`. Depois, `scripts/export.sh` gera Gerbers, furação, BOM/CPL, PDF do esquemático e as imagens em `out/`.

Licença do hardware: **CERN-OHL-P v2** (permissiva), texto completo em [LICENSE](LICENSE). Os scripts em `scripts/` seguem a licença MIT do projeto.
