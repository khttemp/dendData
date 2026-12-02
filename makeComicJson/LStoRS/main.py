import os
import struct
import sys
import traceback
import configparser
import json

config = configparser.ConfigParser()
config.read("config.ini")

sys.path.append(config.get("PROGRAM_PATH", "path"))
from program.sub.cmdList import cmdList
from program.sub.railEditor.dendDecrypt.LSdecrypt import RailDecrypt as LSRailDecrypt
from program.sub.railEditor.dendDecrypt.BSdecrypt import RailDecrypt as BSRailDecrypt
from program.sub.railEditor.dendDecrypt.CSdecrypt import RailDecrypt as CSRailDecrypt
from program.sub.railEditor.dendDecrypt.RSdecrypt import RailDecrypt as RSRailDecrypt

binPath = config.get("BIN_PATH", "path")

def decryptScript(scriptPath):
    try:
        jsonInfo = {}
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
        jsonInfo["imgList"] = imgNameList
        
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
        jsonInfo["seList"] = seList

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
        jsonInfo["bgmList"] = bgmList

        # ReadComicData
        index += 1
        num = struct.unpack("<H", line[index:index+2])[0]
        index += 2

        comicCmdList = []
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
        jsonInfo["comicCmdList"] = comicCmdList

        if index < size:
            print("WARNING 未参照の範囲があります")
            sys.exit()
        return jsonInfo
    except Exception:
        w = open("error.log", "w")
        w.write(traceback.format_exc())
        w.close()
        sys.exit()

def makeScript(script, game, newScript):
    path = os.path.join(os.getcwd(), script)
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

    newPath = os.path.join(os.getcwd(), newScript)
    print(newScript)
    jsonInfoList = []
    for script in decryptFile.comicScriptList:
        scriptNum = script[0]
        scriptType = script[1]
        waitRail = script[2]
        
        comicScriptFolder = "{0}/{1}/script".format(binPath, game)
        scriptPath = os.path.join(comicScriptFolder, "comic{0:03d}.bin".format(scriptNum))
        print(scriptPath)
        jsonInfo = decryptScript(scriptPath)
        jsonInfo["scriptNum"] = scriptNum
        jsonInfo["scriptType"] = scriptType
        jsonInfo["waitRail"] = waitRail
        jsonInfoList.append(jsonInfo)

    with open(newPath, "w", encoding="utf-8") as w:
        json.dump(jsonInfoList, w, ensure_ascii=False, indent=4)

gameList = [
    "LS",
    "BS",
    "CS",
    "RS",
]

for game in gameList:
    gamePath = "{0}/{1}/RAIL".format(binPath, game)
    for file in os.listdir(gamePath):
        fileName = os.path.splitext(os.path.basename(file))[0]
        makeScript(os.path.join("{0}/{1}/RAIL/".format(binPath, game), file), game, "{0}_comic.json".format(fileName))
