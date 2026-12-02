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

initStartVer = 129
binPath = config.get("BIN_PATH", "path")

def search(scriptFolder, findFile):
    global initStartVer

    startVer = initStartVer
    while True:
        if startVer == 99:
            break
        folder = "{0}/ver{1}".format(binPath, startVer)
        path = os.path.join(os.getcwd(), folder, scriptFolder, findFile)
        if os.path.exists(path):
            return path

        path2 = os.path.join(os.getcwd(), folder, "comic_cmn", findFile)
        if os.path.exists(path2):
            return path2
        
        startVer -= 1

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

def makeScript(script, comicScriptFolder, newScript):
    path = os.path.join(os.getcwd(), script)
    f = open(path, "r", encoding="utf-8")
    lines = f.readlines()
    f.close()

    scriptCnt = 0

    newPath = os.path.join(os.getcwd(), newScript)
    print(newScript)
    jsonInfoList = []

    readFlag = False
    for line in lines:
        line = line.strip()
        arr = line.split("\t")
        if "ComicScript" in line:
            scriptCnt = int(arr[1])
            readFlag = True
            continue
        else:
            if not readFlag:
                continue

        if len(arr) < 5:
            continue

        scriptCnt -= 1
        scriptNum = arr[1]
        scriptType = arr[2]
        waitRail = arr[3]

        scriptPath = search(comicScriptFolder, "comic{0}.bin".format(scriptNum))
        print(scriptPath)
        jsonInfo = decryptScript(scriptPath)
        jsonInfo["scriptNum"] = scriptNum
        jsonInfo["scriptType"] = scriptType
        jsonInfo["waitRail"] = waitRail
        jsonInfoList.append(jsonInfo)

        if scriptCnt <= 0:
            break

    with open(newPath, "w", encoding="utf-8") as w:
        json.dump(jsonInfoList, w, ensure_ascii=False, indent=4)


makeScript("{0}/hx200/stagedata.txt".format(binPath), "comic_hx200", "hx200(ver129)_comic.json")
makeScript("{0}/e233/stagedata.txt".format(binPath), "comic_e233", "e233(ver129)_comic.json")
makeScript("{0}/tq5050/stagedata.txt".format(binPath), "comic_tq5050", "tq5050(ver129)_comic.json")
makeScript("{0}/tq5000/stagedata.txt".format(binPath), "comic_tq5000", "tq5000(ver129)_comic.json")
makeScript("{0}/tq300/stagedata.txt".format(binPath), "comic_tq300", "tq300(ver129)_comic.json")
makeScript("{0}/tq8500/stagedata.txt".format(binPath), "comic_tq8500", "tq8500(ver129)_comic.json")
makeScript("{0}/tq8500＿last/stagedata.txt".format(binPath), "comic_tq8500_last", "tq8500＿last(ver129)_comic.json")
