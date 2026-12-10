# Ajustes aplicados sobre o roteamento automático (coordenadas absolutas em mm)
# D2 deslocado 1 mm para a direita depois do roteamento
add_seg("LED_A", pcbnew.B_Cu, 0.3, (204.0, 69.46), (205.0, 69.46))
# toco duplicado deixado pelo Freerouting perto de U3
del_seg("+3V3", (139.9881, 100.3346), (139.9881, 100.9882), pcbnew.B_Cu)
