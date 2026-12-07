import os
import sys
import configparser
import traceback
import struct
from pathlib import Path
import json

config = configparser.ConfigParser()
config.read("config.ini")

sys.path.append(config.get("PROGRAM_PATH", "path"))
from program.sub.cmdList import cmdList
from program.sub.mdlBin.dendDecrypt.decrypt import MdlBinDecrypt
from program.sub.railEditor.dendDecrypt.LSdecrypt import RailDecrypt as LSRailDecrypt
from program.sub.railEditor.dendDecrypt.BSdecrypt import RailDecrypt as BSRailDecrypt
from program.sub.railEditor.dendDecrypt.CSdecrypt import RailDecrypt as CSRailDecrypt
from program.sub.railEditor.dendDecrypt.RSdecrypt import RailDecrypt as RSRailDecrypt

binPath = config.get("BIN_PATH", "path")
mdlBinInfoList = []

lsBtlScript = {
    "RAIL001": 0,
    "RAIL002": 0, # 宝塚線 8200系
    "RAIL003": 1, # 京都線
    "RAIL004": 2, # 宝塚線 アーバン
    "RAIL005": 3, # 京津線
    "RAIL006": 4, # 宝塚線 7000系
    "RAIL007": 5, # 宝塚線 86
    "RAIL008": 6, # 宝塚線 デキ3
    "RAIL010": 0, # 電D沿線 宝塚線（旧バージョン？）
    "RAIL011": 0, # 電D沿線 宝塚線
    "RAIL012": 1, # 電D沿線 京都線
    "RAIL013": 3, # 電D沿線 京津線
    "RAIL020": 0, # 二人バトル宝塚線
    "RAIL021": 1, # 二人バトル京都線
    "RAIL022": 3, # 二人バトル京津線
}

START_COUNT = "StartCount"
KEISUKE_COUNT = "KEISUKE_COUNT"
USO_COUNT = "USO_COUNT"
SHOW_GOAL = "ShowGoal"
TRACK_BOMB = "TRACK_BOMB"
N_ADD_OBJ = "N_ADD_OBJ"
N_CHANGE_ANIME = "N_CHANGE_ANIME"
ADD_OBJ = "ADD_OBJ"
FIRST_OBJ_SET_ANIME = "FIRST_OBJ_SET_ANIME"
CHANGE_CHILDOBJ_ANIME = "CHANGE_CHILDOBJ_ANIME"
RAIL_ANIME_CHANGE = "RAIL_ANIME_CHANGE"
FIRST_OBJ_SET_ANIME_SCENE = "FIRST_OBJ_SET_ANIME_SCENE"
TRAIN_ANIME_CHANGE = "TRAIN_ANIME_CHANGE"
AMB_ANIME = "AMB_ANIME"

MDLBIN_COMICSCRIPT = [
    START_COUNT,
    KEISUKE_COUNT,
    USO_COUNT,
    SHOW_GOAL,
    TRACK_BOMB,
    N_ADD_OBJ,
    N_CHANGE_ANIME,
    ADD_OBJ,
    FIRST_OBJ_SET_ANIME,
    FIRST_OBJ_SET_ANIME_SCENE,
]

IS_START = "IsStart"
IS_TRAIN_HIT = "IS_TRAIN_HIT"
MDLBIN_SCRIPT = [
    IS_START,
    IS_TRAIN_HIT,
    ADD_OBJ
]

def searchMdlBinInfo(game, binScript):
    mdlBinInfo = next((item for item in mdlBinInfoList if item.get("binName") == "{}/{}".format(game, binScript)), None)
    if mdlBinInfo is None:
        print("[WARNING] 探せないmdlBin:", "{}/{}".format(game, binScript))
    return mdlBinInfo

def decryptScript(scriptPath, game, baseBinList, binScriptSectionList, binAnimeList=None):
    try:
        try:
            f = open(scriptPath, "rb")
            line = f.read()
            f.close()
        except FileNotFoundError:
            print("指定されたファイルが見つかりません。終了します。")
            sys.exit()

        size = len(line)
        index = 16
        header = line[0:index]
        if header != b'DEND_COMICSCRIPT':
            print("バイナリファイルがコミックスクリプトではありません")
            sys.exit()
        index += 1

        # ReadComicImg
        imgCnt = line[index]
        imgList = []
        index += 1
        for i in range(imgCnt):
            b = line[index]
            index += 1
            text = line[index:index+b].decode()
            imgList.append(text)
            index += b

        imgNameList = []
        # ReadComicSize
        b = line[index]
        index += 1
        for i in range(b):
            imgIndex = line[index]
            if imgIndex < len(imgList):
                imgNameList.append(imgList[imgIndex])
            else:
                print("空のindexあり", scriptPath)
                imgNameList.append("")
            index += 1
            for j in range(4):
                text = line[index:index+4]
                f = struct.unpack("<f", text)[0]
                index += 4
        
        # ReadSE
        seList = []
        secnt = line[index]
        index += 1
        for i in range(secnt):
            b = line[index]
            index += 1
            text = line[index:index+b].decode()
            seList.append(text)
            index += b
            index += 1

        # ReadBGM
        bgmList = []
        bgmcnt = line[index]
        index += 1
        for i in range(bgmcnt):
            b = line[index]
            index += 1
            text = line[index:index+b].decode()
            bgmList.append(text)
            index += b
            index += 1
            index += 4
            index += 4

        # ReadComicData
        index += 1
        num = struct.unpack("<H", line[index:index+2])[0]
        index += 2

        comicCmdList = []
        n_add_dict = {}
        for i in range(num):
            comicCmdInfo = []
            if index >= size:
                print("参照するindexがバイナリファイルの範囲を超えています")
                sys.exit()

            num2 = struct.unpack("<H", line[index:index+2])[0]
            index += 2

            if num2 < 0 or num2 >= len(cmdList)-1:
                print("定義されてないコマンド番号です({0})。読込を終了します。".format(num2))
                sys.exit()

            comicCmdInfo.append(cmdList[num2])
            b = line[index]
            index += 1
            if b >= 16:
                print("script Error!")
                b = 16
            
            for j in range(b):
                f = struct.unpack("<f", line[index:index+4])[0]
                f = round(f, 5)
                comicCmdInfo.append(f)
                index += 4
            comicCmdList.append(comicCmdInfo)

            if cmdList[num2] in MDLBIN_COMICSCRIPT:
                setMdlBinInfoByComicScript(comicCmdInfo, os.path.basename(scriptPath), game, 
                                        baseBinList, binScriptSectionList, binAnimeList, n_add_dict)

        if index < size:
            print("WARNING 未参照の範囲があります")
            sys.exit()
    except Exception:
        print(traceback.format_exc())
        sys.exit()

def setMdlBinInfoByComicScript(comicCmdList, comicScriptFile, game, baseBinList, binScriptSectionList, binAnimeList, n_add_dict):
    global mdlBinInfoList

    # TRACK_BOMB (LS/BS)
    if comicCmdList[0] == TRACK_BOMB:
        if game in ["LS", "BS"]:
            fileIndex = 0
            binSectionList = binScriptSectionList[fileIndex]
            binFileName = baseBinList[fileIndex]
            if game == "LS":
                section = "0-66"
            else:
                section = "0-25"
        else:
            return
    elif comicCmdList[0] == START_COUNT:
        fileIndex = -1
        binSectionList = binScriptSectionList[fileIndex]
        binFileName = baseBinList[fileIndex]
        section = "0-0"
    elif comicCmdList[0] == SHOW_GOAL:
        fileIndex = -1
        binSectionList = binScriptSectionList[fileIndex]
        binFileName = baseBinList[fileIndex]
        section = "1-0"
    elif comicCmdList[0] == KEISUKE_COUNT:
        fileIndex = -1
        binSectionList = binScriptSectionList[fileIndex]
        binFileName = baseBinList[fileIndex]
        section = "2-0"
    elif comicCmdList[0] == USO_COUNT:
        fileIndex = -1
        binSectionList = binScriptSectionList[fileIndex]
        binFileName = baseBinList[fileIndex]
        section = "4-0"
    # N_ADD_OBJ
    elif comicCmdList[0] == N_ADD_OBJ:
        fileIndex = int(comicCmdList[2])
        n_add_dict[int(comicCmdList[1])] = fileIndex
        binSectionList = binScriptSectionList[fileIndex]
        section = "{}-{}".format(int(comicCmdList[3]), int(comicCmdList[4]))
        binFileName = baseBinList[fileIndex]
    # N_CHANGE_ANIME
    elif comicCmdList[0] == N_CHANGE_ANIME:
        fileIndex = n_add_dict[int(comicCmdList[1])]
        binSectionList = binScriptSectionList[fileIndex]
        section = "{}-{}".format(int(comicCmdList[2]), int(comicCmdList[3]))
        binFileName = baseBinList[fileIndex]
    # ADD_OBJ
    # 実例はCOMIC999.binのみ
    elif comicCmdList[0] == ADD_OBJ:
        fileIndex = 0
        binSectionList = binScriptSectionList[fileIndex]
        section = "{}-{}".format(int(comicCmdList[1]), int(comicCmdList[2]))
        binFileName = baseBinList[fileIndex]
    # FIRST_OBJ_SET_ANIME
    elif comicCmdList[0] == FIRST_OBJ_SET_ANIME:
        binAnimeInfo = binAnimeList[int(comicCmdList[1])]
        fileIndex = binAnimeInfo[0]
        binSectionList = binScriptSectionList[fileIndex]
        section = "{}-{}".format(int(comicCmdList[2]), int(comicCmdList[3]))
        binFileName = baseBinList[fileIndex]
    # FIRST_OBJ_SET_ANIME_SCENE
    elif comicCmdList[0] == FIRST_OBJ_SET_ANIME_SCENE:
        binAnimeInfo = binAnimeList[int(comicCmdList[2])]
        fileIndex = binAnimeInfo[0]
        binSectionList = binScriptSectionList[fileIndex]
        section = "{}-{}".format(int(comicCmdList[3]), int(comicCmdList[4]))
        binFileName = baseBinList[fileIndex]

    if section not in binSectionList:
        print("[WARNING] file:{} cmd:{}".format(comicScriptFile, comicCmdList))
        print("[WARNING] section:{}, {}".format(section, binFileName))
    else:
        mdlBinInfo = searchMdlBinInfo(game, binFileName)
        if mdlBinInfo is not None:
            comic = "{}-【{} [{}]】".format(comicScriptFile, comicCmdList[0], section)
            if comic not in mdlBinInfo["data"][section]["usedList"]:
                mdlBinInfo["data"][section]["usedList"].append(comic)
        else:
            print("[WARNING] 探せないMDLBIN!", "{}/{}".format(game, binFileName))

def setMdlBinInfoByScript(sourceSection, scriptData, scriptFile, game):
    global mdlBinInfoList

    # IsStart
    if cmdList[scriptData[1]] == IS_START:
        nextSection = "{}-{}".format(int(scriptData[4]), int(scriptData[5]))
    # IS_TRAIN_HIT
    elif cmdList[scriptData[1]] == IS_TRAIN_HIT:
        nextSection = "{}-{}".format(int(scriptData[7]), int(scriptData[8]))
    # ADD_OBJ
    elif cmdList[scriptData[1]] == ADD_OBJ:
        nextSection = "{}-{}".format(int(scriptData[4]), int(scriptData[5]))

    mdlBinInfo = searchMdlBinInfo(game, scriptFile)
    if mdlBinInfo is not None:
        mdlBinScript = "{}-【{} [{}]】".format(scriptFile, cmdList[scriptData[1]], sourceSection)
        if mdlBinScript not in mdlBinInfo["data"][nextSection]["usedList"]:
            mdlBinInfo["data"][nextSection]["usedList"].append(mdlBinScript)
    else:
        print("[WARNING] 探せないMDLBIN!", "{}/{}".format(game, scriptFile))

def readScript(script, game, railDecryptFile):
    global mdlBinInfoList

    allBinScriptPathList = []

    if game == "LS":
        baseBinList = []
        if railDecryptFile is not None:
            baseBinList.append("SCENE3DOBJ.bin")

            railFileName = os.path.splitext(os.path.basename(script))[0]
            btlScriptNum = lsBtlScript[railFileName]
            if btlScriptNum != "":
                btlScript = "BTL_{:02d}.bin".format(btlScriptNum)
                baseBinList.append(btlScript)
            baseBinList.append("COUNT.bin")
        # OP_ANIME.bin
        else:
            baseBinList.append("SCENE3DOBJ.bin")
            baseBinList.append(os.path.basename(script))
    else:
        baseBinList = railDecryptFile.baseBinList
        baseBinList.append("COUNT.bin")

    binScriptSectionList = []
    for binScript in baseBinList:
        if binScript == "":
            binScriptSectionList.append([])
            continue

        binFolderPath = "{0}/{1}/bin/".format(binPath, game)
        binFilePath = os.path.join(binFolderPath, binScript)
        allBinScriptPathList.append(binFilePath)

        mdlBinDecryptFile = MdlBinDecrypt(binFilePath, cmdList)
        if mdlBinDecryptFile.open():
            print(binScript)
            mdlBinInfo = next((item for item in mdlBinInfoList if item.get("binName") == "{}/{}".format(game, binScript)), None)
            if mdlBinInfo is None:
                mdlBinInfo = {
                    "binName": "{}/{}".format(game, binScript)
                }
                imgSizeList = mdlBinDecryptFile.imgSizeList
                imgList = mdlBinDecryptFile.imgList
                imageNameList = [
                    imgList[n[0]]["imgName"] if n[0] >= 0 and n[0] < len(imgList) else ""
                    for n in imgSizeList
                ]
                mdlBinInfo["imgList"] = imageNameList

                smfList = mdlBinDecryptFile.smfList
                mdlBinInfo["smfList"] = smfList

                wavList = mdlBinDecryptFile.wavList
                wavNameList = [n[0] for n in wavList]
                mdlBinInfo["wavList"] = wavNameList

                mdlBinInfo["data"] = {}
                mdlBinInfoList.append(mdlBinInfo)

            sectionList = []
            for num, scriptDataInfoList in enumerate(mdlBinDecryptFile.scriptDataAllInfoList):
                for listNum, scriptDataInfo in enumerate(scriptDataInfoList):
                    section = "{}-{}".format(num, listNum)
                    sectionList.append(section)
                    if section not in mdlBinInfo["data"]:
                        mdlBinInfo["data"][section] = {}

                    headerInfo = scriptDataInfo[0]
                    mdlBinInfo["data"][section]["delay"] = headerInfo[0]
                    nextSection = "{}-{}".format(headerInfo[1], headerInfo[2])
                    mdlBinInfo["data"][section]["nextSection"] = nextSection

                    mdlBinInfo["data"][section]["scriptList"] = []
                    for scriptData in scriptDataInfo[1:]:
                        scriptInfo = [
                            scriptData[0], cmdList[scriptData[1]]
                        ]
                        paramCnt = scriptData[2]
                        for i in range(paramCnt):
                            scriptInfo.append(scriptData[4 + i])
                        mdlBinInfo["data"][section]["scriptList"].append(scriptInfo)

                    if "usedList" not in mdlBinInfo["data"][section]:
                        mdlBinInfo["data"][section]["usedList"] = []
                    if section == "0-0":
                        initSection = "{}-【init [{}]】".format(os.path.basename(binScript), section)
                        if initSection not in mdlBinInfo["data"][section]["usedList"]:
                            mdlBinInfo["data"][section]["usedList"].append(initSection)

            for num, scriptDataInfoList in enumerate(mdlBinDecryptFile.scriptDataAllInfoList):
                for listNum, scriptDataInfo in enumerate(scriptDataInfoList):
                    for scriptData in scriptDataInfo[1:]:
                        if cmdList[scriptData[1]] in MDLBIN_SCRIPT:
                            section = "{}-{}".format(num, listNum)
                            setMdlBinInfoByScript(section, scriptData, os.path.basename(binScript), game) 

            binScriptSectionList.append(sectionList)
        else:
            print("[WARNING] 読み込めないファイル:{}".format(binFilePath))
            binScriptSectionList.append(None)

    if railDecryptFile is not None:
        for binAnimeList in railDecryptFile.binAnimeList:
            if game == "LS":
                fileIndex = 0
            else:
                fileIndex = binAnimeList[0]
            binSectionList = binScriptSectionList[fileIndex]
            if binSectionList is None:
                print("[WARING] 存在しないファイルの参照")
                continue

            section = "{}-{}".format(binAnimeList[1], binAnimeList[2])
            binFileName = baseBinList[fileIndex]
            if section not in binSectionList:
                print("[WARNING] section:{}, {}".format(section, binFileName))
            else:
                mdlBinInfo = searchMdlBinInfo(game, binFileName)
                if mdlBinInfo is not None:
                    anime = "{}-【BIN_ANIME [{}]】".format(os.path.basename(script), section)
                    if anime not in mdlBinInfo["data"][section]["usedList"]:
                        mdlBinInfo["data"][section]["usedList"].append(anime)
                else:
                    print("[WARNING] BIN_ANIME add Fail...")

    if railDecryptFile is not None:
        for comicScript in railDecryptFile.comicScriptList:
            scriptNum = comicScript[0]
            comicScriptFolder = "{0}/{1}/script".format(binPath, game)
            scriptPath = os.path.join(comicScriptFolder, "comic{0:03d}.bin".format(scriptNum))
            decryptScript(scriptPath, game, baseBinList, binScriptSectionList, railDecryptFile.binAnimeList)
        
        if game == "LS":
            fileIndex = 0
            binSectionList = binScriptSectionList[fileIndex]
            binFileName = baseBinList[fileIndex]

            for smfInfo in railDecryptFile.smfList:
                smfName = smfInfo[0]
                tempList = smfInfo[-1]
                if len(tempList) > 0:
                    for tempInfo in tempList:
                        section = "{}-{}".format(tempInfo[0], tempInfo[1])
                        if section not in binSectionList:
                            print("[WARNING] section:{}, {}".format(section, binFileName))
                        else:
                            mdlBinInfo = searchMdlBinInfo(game, binFileName)
                            if mdlBinInfo is not None:
                                smf = "SMF[{}]-【ANIME [{}]】".format(smfName, section)
                                if smf not in mdlBinInfo["data"][section]["usedList"]:
                                    mdlBinInfo["data"][section]["usedList"].append(smf)
                            else:
                                print("[WARNING] LS SMF add Fail...")

            for ambInfo in railDecryptFile.ambList:
                if ambInfo[4] != -1:
                    railNo = ambInfo[0]
                    railPos = ambInfo[2]
                    pos = ambInfo[1]
                    if pos >= 100:
                        fileIndex = 1
                    else:
                        fileIndex = 0
                    binSectionList = binScriptSectionList[fileIndex]
                    binFileName = baseBinList[fileIndex]
                    section = "{}-{}".format(ambInfo[3], ambInfo[4])
                    if section not in binSectionList:
                        print("[WARNING] section:{}, {}".format(section, binFileName))
                    else:
                        mdlBinInfo = searchMdlBinInfo(game, binFileName)
                        if mdlBinInfo is not None:
                            rail = "{}, RAIL_NO.{}_{}-【ANIME [{}]】".format(os.path.basename(script), railNo, railPos, section)
                            if rail not in mdlBinInfo["data"][section]["usedList"]:
                                mdlBinInfo["data"][section]["usedList"].append(rail)
                        else:
                            print("[WARNING] LS RailNo add Fail...")
        else:
            if game == "BS":
                fileIndex = 0
                binSectionList = binScriptSectionList[fileIndex]
                binFileName = baseBinList[fileIndex]

                for smfInfo in railDecryptFile.smfList:
                    smfName = smfInfo[0]
                    tempList = smfInfo[-1]
                    if len(tempList) > 0:
                        for tempInfo in tempList:
                            section = "{}-{}".format(tempInfo[1], tempInfo[2])
                            if section not in binSectionList:
                                print("[WARNING] section:{}, {}".format(section, binFileName))
                            else:
                                mdlBinInfo = searchMdlBinInfo(game, binFileName)
                                if mdlBinInfo is not None:
                                    smf = "SMF[{}]-【ANIME [{}]】".format(smfName, section)
                                    if smf not in mdlBinInfo["data"][section]["usedList"]:
                                        mdlBinInfo["data"][section]["usedList"].append(smf)
                                else:
                                    print("[WARNING] BS SMF add Fail...")
            
            for else3Info in railDecryptFile.else3List:
                railNo = else3Info[0]
                for tempInfo in else3Info[1]:
                    if tempInfo[3] == -1:
                        continue
                    fileIndex = tempInfo[2]
                    binSectionList = binScriptSectionList[fileIndex]
                    binFileName = baseBinList[fileIndex]
                    railPos = tempInfo[0]
                    section = "{}-{}".format(tempInfo[3], tempInfo[4])
                    if section not in binSectionList:
                        print("[WARNING] section:{}, {}".format(section, binFileName))
                    else:
                        mdlBinInfo = searchMdlBinInfo(game, binFileName)
                        if mdlBinInfo is not None:
                            rail = "{}, RAIL_NO.{}_{}-【ANIME [{}]】".format(os.path.basename(script), railNo, railPos, section)
                            if rail not in mdlBinInfo["data"][section]["usedList"]:
                                mdlBinInfo["data"][section]["usedList"].append(rail)
                        else:
                            print("[WARNING] BS RailNo add Fail...")
    # OP_ANIME.bin
    else:
        for comicScript in ["OP.bin", "COMIC998.bin", "COMIC999.bin"]:
            comicScriptFolder = "{0}/{1}/script".format(binPath, game)
            scriptPath = os.path.join(comicScriptFolder, comicScript)
            decryptScript(scriptPath, game, baseBinList, binScriptSectionList)

    return allBinScriptPathList

def setCountBinUsedList():
    gameList = [
        "LS",
        "BS",
        "CS",
        "RS",
    ]
    for game in gameList:
        mdlBinInfo = searchMdlBinInfo(game, "COUNT.bin")
        mdlBinInfo["data"]["1-1"]["usedList"].append("自走不能")
        if game in ["LS", "BS"]:
            mdlBinInfo["data"]["3-0"]["usedList"].append("Pauseメニューの[PAUSE]")
            mdlBinInfo["data"]["3-5"]["usedList"].append("バトルに戻るの配置[英語]")
            mdlBinInfo["data"]["3-6"]["usedList"].append("バトルをやめるの配置[英語]")
            mdlBinInfo["data"]["3-8"]["usedList"].append("バトルに戻るの配置[日本語]")
            mdlBinInfo["data"]["3-9"]["usedList"].append("バトルをやめるの配置[日本語]")
            mdlBinInfo["data"]["3-11"]["usedList"].append("Pauseメニューで選択された")
            mdlBinInfo["data"]["3-12"]["usedList"].append("Pauseメニューで選択されてない")
            mdlBinInfo["data"]["3-13"]["usedList"].append("Pauseメニューでボタン押下")
            mdlBinInfo["data"]["3-14"]["usedList"].append("Pauseメニューを消す")
        if game in ["BS", "CS", "RS"]:
            mdlBinInfo["data"]["5-0"]["usedList"].append("ボーナス")

def setMdlBinUsedInfo(allBinScriptPathList):
    global mdlBinInfoList

    for binFilePath in allBinScriptPathList:
        mdlBinDecryptFile = MdlBinDecrypt(binFilePath, cmdList)
        if mdlBinDecryptFile.open():
            game = binFilePath.split("/")[-3]
            binFile = binFilePath.split("/")[-1]
            mdlBinInfo = searchMdlBinInfo(game, binFile)
            for num, scriptDataInfoList in enumerate(mdlBinDecryptFile.scriptDataAllInfoList):
                for listNum, scriptDataInfo in enumerate(scriptDataInfoList):
                    section = "{}-{}".format(num, listNum)

                    if "usedFlag" not in mdlBinInfo["data"][section]:
                        mdlBinInfo["data"][section]["usedFlag"] = True
                        if len(mdlBinInfo["data"][section]["usedList"]) == 0:
                            mdlBinInfo["data"][section]["usedFlag"] = False

            for num, scriptDataInfoList in enumerate(mdlBinDecryptFile.scriptDataAllInfoList):
                for listNum, scriptDataInfo in enumerate(scriptDataInfoList):
                    section = "{}-{}".format(num, listNum)
                    headerInfo = scriptDataInfo[0]
                    nextSection = "{}-{}".format(headerInfo[1], headerInfo[2])
                    nextSectionDesc = "{}-【next [{}]】".format(os.path.basename(binFilePath), section)
                    if nextSection not in mdlBinInfo["data"]:
                        print("NEXTなし", nextSection, os.path.basename(binFilePath))
                        continue

                    if nextSectionDesc not in mdlBinInfo["data"][nextSection]["usedList"]:
                        mdlBinInfo["data"][nextSection]["usedList"].append(nextSectionDesc)

                    if section != nextSection:
                        if mdlBinInfo["data"][section]["usedFlag"] and not mdlBinInfo["data"][nextSection]["usedFlag"]:
                            mdlBinInfo["data"][nextSection]["usedFlag"] = mdlBinInfo["data"][section]["usedFlag"]

def readRailScript(railScript, game):
    path = os.path.join(os.getcwd(), railScript)
    decryptFile = None
    if game == "LS":
        decryptFile = LSRailDecrypt(path)
    elif game == "BS":
        decryptFile = BSRailDecrypt(path)
    elif game == "CS":
        decryptFile = CSRailDecrypt(path)
    elif game == "RS":
        decryptFile = RSRailDecrypt(path)
    
    if not decryptFile.open():
        decryptFile.printError()
        sys.exit()
    print(railScript)
    return readScript(railScript, game, decryptFile)

gameList = [
    "LS",
    "BS",
    "CS",
    "RS",
]
allBinScriptPathList = []
for game in gameList:
    if game == "LS":
        readBinScriptPathList = readScript("{0}/{1}/bin/OP_ANIME.bin".format(binPath, game), game, None)
        allBinScriptPathList.extend(readBinScriptPathList)

    gamePath = "{0}/{1}/RAIL".format(binPath, game)
    for file in os.listdir(gamePath):
        readBinScriptPathList = readRailScript(os.path.join(gamePath, file), game)
        allBinScriptPathList.extend(readBinScriptPathList)

setCountBinUsedList()
setMdlBinUsedInfo(list(set(allBinScriptPathList)))
for mdlBinInfo in mdlBinInfoList:
    os.makedirs(os.path.dirname(mdlBinInfo["binName"]), exist_ok=True)
    with open("{}.json".format(os.path.splitext(mdlBinInfo["binName"])[0]), "w", encoding="utf-8") as w:
        json.dump(mdlBinInfo, w, ensure_ascii=False, indent=4)

allReadedPath = [Path(p) for p in dict.fromkeys(allBinScriptPathList)]
for game in gameList[0:2]:
    gamePath = "{0}/{1}/bin".format(binPath, game)
    for file in os.listdir(gamePath):
        path = Path(os.path.join(gamePath, file))
        if path not in allReadedPath:
            print(path)