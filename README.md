# MELCloud VMC

Integração para o Home Assistant que controla VMC Mitsubishi Electric (Lossnay) registadas no **MELCloud** clássico.

A integração oficial MELCloud suporta ar condicionado e bombas de calor, mas ignora as VMC. Esta reutiliza a sessão da integração oficial, por isso não pede credenciais.

## O que cria

- Ventilador com velocidades e modo (Recuperação, Bypass, Automático)
- Temperatura interior e exterior medidas pela VMC

## Instalar

1. Configurar primeiro a integração oficial MELCloud.
2. No HACS, adicionar este repositório como repositório personalizado, tipo Integração, e transferir.
3. Reiniciar o Home Assistant.
4. Definições → Dispositivos e serviços → Adicionar integração → **MELCloud VMC**.

Projeto não oficial, sem ligação à Mitsubishi Electric.
