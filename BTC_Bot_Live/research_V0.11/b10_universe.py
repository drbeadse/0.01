"""research_V0.11 batch B10 (PREREG.md section 13): the fixed symbol lists of the survivorship-free Binance universe.

Written before any B10 result existed (PREREG 2.13). The bucket listing of data.binance.vision is served from
s3-ap-northeast-1.amazonaws.com, which is not an allowed host (PREREG 2.1), so every USDT spot pair cannot be listed. The universe is
therefore built from this fixed candidate list of Binance USDT spot base assets, listed and delisted (written from the public listing
history known to the batch author, before any download), each probed on data.binance.vision (a 404 = the symbol has no file that month).
This is deviation D-B10-1: a coin missing from this list can never enter the universe. Delisted coins (LUNA, FTT, BCC, BCHABC, BCHSV,
VEN, XZC, LEND, NPXS, BTT, MCO, KEEP, NU, ANC, MIR, SRM, ...) are in the list, so the universe is survivorship-free within the list.

The exclusion lists implement 'no stablecoins, wrapped tokens, NFT or fan tokens' (B10.3) and the note's 'stablecoins and
wrapped/leveraged tokens excluded' (multi_asset.md, research hygiene R7). Readings fixed here (D-B10-2): stablecoins include fiat tokens
and pegged tokens (PAXG, gold); wrapped tokens include staking receipts (BETH, WBETH, BNSOL); NFT tokens are tokens that are NFTs or
NFT-collection tokens (APENFT, symbol NFT), not the coins of gaming or metaverse platforms; fan tokens are the club tokens listed on
Binance; Binance leveraged tokens (UP/DOWN, BULL/BEAR) are not coins and are excluded. The PREREG's own exit rule (median absolute
daily move < 0.5%) removes any pegged coin these lists miss."""

CANDIDATES = """
BTC ETH BNB BCC NEO LTC QTUM ADA XRP EOS IOTA XLM ONT TRX ETC ICX VEN NULS VET BCHABC BCHSV LINK WAVES BTT ONG HOT ZIL ZRX FET BAT
XMR ZEC IOST CELR DASH NANO OMG THETA ENJ MITH MATIC ATOM TFUEL ONE FTM ALGO GTO ERD DOGE DUSK ANKR WIN COS NPXS COCOS MTL TOMO PERL
DENT MFT KEY STORM DOCK WAN FUN CVC CHZ BAND BEAM XTZ REN RVN HC HBAR NKN STX KAVA ARPA IOTX RLC MCO CTXC BCH TROY VITE FTT OGN DREP
TCT WRX BTS LSK BNT LTO STRAT AION MBL COTI STPT WTC DATA XZC SOL CTSI HIVE CHR GXS ARDR LEND MDT STMX KNC REP LRC PNT COMP SC ZEN SNX
VTHO DGB SXP MKR DCR STORJ MANA YFI BAL BLZ IRIS KMD JST SRM ANT CRV SAND OCEAN NMR DOT LUNA RSR TRB BZRX SUSHI YFII KSM EGLD DIA
RUNE FIO UMA BEL WING UNI NBS OXT SUN AVAX HNT FLM ORN UTK XVS ALPHA AAVE NEAR FIL INJ AUDIO CTK AKRO AXS HARD DNT STRAX UNFI ROSE AVA
XEM SKL GRT 1INCH REEF CELO RIF BTCST TRU CKB TWT FIRO LIT SFP DODO CAKE BADGER FIS OM POND DEGO ALICE LINA PERP RAMP SUPER CFX EPS
AUTO TKO PUNDIX TLM BTG MIR FORTH BAKE BURGER SLP SHIB ICP AR POLS MDX MASK LPT NU XVG ATA GTC TORN KEEP ERN KLAY PHA BOND MLN DEXE
C98 CLV QNT FLOW TVK MINA RAY FARM ALPACA QUICK MBOX FOR REQ GHST WAXP TRIBE GNO XEC ELF DYDX POLY IDEX VIDT GALA ILV YGG SYS DF FIDA
FRONT CVP AGLD RAD BETA RARE CHESS ADX AUCTION DAR BNX RGT MOVR ENS KP3R QI POWR VGX JASMY AMP PLA PYR RNDR ALCX MC ANY BICO FLUX
FXS VOXEL HIGH CVX PEOPLE OOKI SPELL JOE ACH IMX GLMR LOKA SCRT API3 BTTC ACA ANC XNO WOO T ASTR GMT KDA APE BSW BIFI MULTI STEEM MOB
NEXO REI GAL LDO EPX OP LEVER STG LUNC GMX NEBL POLYX APT OSMO HFT PHB HOOK MAGIC HIFI RPL PROS AGIX GNS SYN VIB SSV LQTY AMB GAS GLM
PROM QKC UFT ID ARB LOOM OAX RDNT EDU SUI AERGO PEPE FLOKI AST SNT COMBO MAV PENDLE ARKM WLD SEI CYBER ARK CREAM GFT IQ NTRN TIA MEME
ORDI BEAMX PIVX VIC BLUR VANRY JTO 1000SATS BONK ACE NFP AI XAI MANTA ALT JUP PYTH RONIN DYM PIXEL STRK PORTAL PDA AXL WIF METIS AEVO
BOME ETHFI ENA W TNSR SAGA TAO OMNI REZ BB NOT IO ZK LISTA ZRO G BANANA RENDER TON DOGS SLF POL NEIRO TURBO 1MBABYDOGE CATI HMSTR
EIGEN SCR LUMIA KAIA COW CETUS PNUT ACT USUAL THE ACX ORCA MOVE ME VELODROME VANA 1000CAT PENGU BIO D AIXBT CGPT COOKIE S SOLV TRUMP
ANIME BERA 1000CHEEMS TST LAYER HEI KAITO SHELL RED GPS EPIC BMT FORM NIL PARTI MUBARAK TUT BROCCOLI714 BANANAS31 GUN BABY ONDO
BIGTIME VIRTUAL KERNEL WCT HYPER INIT SIGN STO SYRUP KMNO SXT NXPC AWE HUMA A SOPH RESOLV HOME SPK NEWT SAHARA LA ERA C TREE TOWNS
PROVE PLUME WLFI SOMI OPEN HAEDAL WAL XPL ASTER HOLO DOLO LINEA MITO AVNT ZKC BARD HEMI FF EDEN 0G PUMP IP HYPE
""".split()

# excluded before any download (never fetched)
STABLE = """USDC BUSD TUSD PAX USDP USDS USDSB DAI FDUSD UST USTC SUSD EUR GBP AUD BKRW PAXG AEUR EURI USD1 BFUSD XUSD USDE RLUSD""".split()
WRAPPED = """WBTC WBETH BETH BNSOL WNXM RENBTC""".split()
FAN = """ACM ASR ATM BAR CITY JUV OG PSG LAZIO PORTO SANTOS ALPINE""".split()
NFT = """NFT""".split()
LEVERAGED = """BTCUP BTCDOWN ETHUP ETHDOWN BNBUP BNBDOWN ADAUP ADADOWN LINKUP LINKDOWN XTZUP XTZDOWN EOSUP EOSDOWN TRXUP TRXDOWN XRPUP
XRPDOWN DOTUP DOTDOWN LTCUP LTCDOWN UNIUP UNIDOWN SXPUP SXPDOWN FILUP FILDOWN YFIUP YFIDOWN BCHUP BCHDOWN AAVEUP AAVEDOWN SUSHIUP
SUSHIDOWN XLMUP XLMDOWN 1INCHUP 1INCHDOWN BULL BEAR ETHBULL ETHBEAR EOSBULL EOSBEAR XRPBULL XRPBEAR BNBBULL BNBBEAR""".split()
EXCLUDED = dict(stablecoin=STABLE, wrapped=WRAPPED, fan_token=FAN, nft_token=NFT, leveraged_token=LEVERAGED)

# known renames (old base -> new base); joined only where the files show continuous trading (B10 shared): the new symbol's first kline at
# most 7 days before (a handover overlap) and less than 30 days after the old symbol's last kline, and a price move of at most 90% across
# the join (the split rule's own tests); see b10_data.assets_from_raw
KNOWN_RENAMES = [('BCHABC', 'BCH'), ('MATIC', 'POL'), ('RNDR', 'RENDER'), ('FTM', 'S'), ('EOS', 'A'), ('XZC', 'FIRO'), ('TOMO', 'VIC'),
                 ('STRAT', 'STRAX')]
# not joined: BCC -> BCHABC (the 2018-11 fork distributed BCHSV beside BCHABC, so BCHABC is not the same asset: a fork, not a rename)

def candidates():
    ex = set(b for v in EXCLUDED.values() for b in v)
    seen = []; dup = []
    for b in CANDIDATES:
        if b in seen: dup.append(b); continue
        seen.append(b)
    return [b for b in seen if b not in ex], sorted(set(dup))
