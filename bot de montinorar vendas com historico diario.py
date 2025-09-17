import asyncio
import logging
from telegram import Bot
from web3 import Web3
from datetime import datetime
import sys
import os

# ----- CONFIG -----
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# RPC da BSC (nó público)
BSC_RPC = "https://bsc-dataseed.binance.org/"
w3 = Web3(Web3.HTTPProvider(BSC_RPC))

TOKEN_CONTRACT = Web3.to_checksum_address("0x3a9e15b28E099708D0812E0843a9Ed70c508FB4b")
MIN_TOKENS = 3.0
TOKEN_SYMBOL = "🦊 SNAPPY 🦊"

TOKEN_TELEGRAM = "8349284257:AAEYM_lHXvcckTaqgi5eV95aYCbleKnRU1s"
CHAT_ID = "-1002763255519"

bot = Bot(token=TOKEN_TELEGRAM)
notificados = set()

# Contador de vendas diárias
vendas_hoje = 0
data_atual = datetime.now().date()

# Endereços que indicam VENDA
VENDA_ADDRESSES = {
    "0x7646c457a2c4d260f678f3126fa41e20bfdd1f95",  # LP
    "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c",  # WBNB
    "0x10ed43c718714eb63d5aa57b78b54704e256024e",  # Router
}
VENDA_ADDRESSES = {x.lower() for x in VENDA_ADDRESSES}

# ABI mínima para capturar Transfer + balanceOf
ABI = '''
[
    {"anonymous":false,"inputs":[
        {"indexed":true,"internalType":"address","name":"from","type":"address"},
        {"indexed":true,"internalType":"address","name":"to","type":"address"},
        {"indexed":false,"internalType":"uint256","name":"value","type":"uint256"}
    ],"name":"Transfer","type":"event"},
    {"constant":true,"inputs":[{"name":"account","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"}
]
'''
contract = w3.eth.contract(address=TOKEN_CONTRACT, abi=ABI)


# --- Monitoramento apenas VENDAS ---
async def monitorar():
    global vendas_hoje, data_atual

    logging.info("✅ Bot iniciado. Monitorando VENDAS via Web3 RPC...")

    # Cria filtro para eventos Transfer
    event_filter = contract.events.Transfer.create_filter(from_block="latest")

    while True:
        try:
            for event in event_filter.get_new_entries():
                tx_hash = event["transactionHash"].hex()
                if tx_hash in notificados:
                    continue

                sender = event["args"]["from"].lower()
                receiver = event["args"]["to"].lower()
                amount = event["args"]["value"] / (10 ** 18)

                if amount >= MIN_TOKENS and receiver in VENDA_ADDRESSES:
                    # Reset diário
                    hoje = datetime.now().date()
                    if hoje != data_atual:
                        vendas_hoje = 0
                        data_atual = hoje

                    # Incrementa contador
                    vendas_hoje += 1

                    # Saldo atual da carteira (conversão para checksum address)
                    saldo_restante = contract.functions.balanceOf(Web3.to_checksum_address(sender)).call() / (10 ** 18)

                    # Link correto do BscScan
                    link_bsc = f"https://bscscan.com/tx/{tx_hash}"

                    mensagem = (
                        f"🟥 *VENDA DETECTADA!*\n\n"
                        f"📉 *Quantidade:* `{amount:.4f}` {TOKEN_SYMBOL}\n\n"
                        f"👛 *Carteira que vendeu:*\n`{sender}`\n\n"
                        f"💰 *Saldo atual:* `{saldo_restante:.4f}` {TOKEN_SYMBOL}\n\n"
                        f"📊 *Vendas hoje:* `{vendas_hoje}`\n\n"
                        f"🥬 Mão de alface detected! \n\n"
                        f"🔗 [Ver no BscScan]({link_bsc})"
                    )
                    try:
                        await bot.send_photo(
                            chat_id=CHAT_ID,
                            photo="https://carder.top/imagens/1758045715159-13409920.jpg",
                            caption=mensagem,
                            parse_mode="Markdown",
                        )
                        logging.info("✅ Venda enviada: %s | Vendas hoje: %s", tx_hash, vendas_hoje)
                        notificados.add(tx_hash)
                        await asyncio.sleep(1.5)
                    except Exception as e:
                        logging.error("Erro ao enviar Telegram: %s", e)

        except Exception as e:
            logging.error("Erro no monitoramento: %s", e)
            await asyncio.sleep(10)

        await asyncio.sleep(3)


# --- Executar bot ---
async def main():
    while True:
        try:
            await monitorar()
        except Exception as e:
            logging.critical("Erro crítico, reiniciando script: %s", e)
            await asyncio.sleep(20)
            python = sys.executable
            os.execl(python, python, *sys.argv)


if __name__ == "__main__":
    asyncio.run(main())
