const trainIndexList = {
    "LS":[
        "H2000",
        "H8200",
        "H2300",
        "JR223",
        "21000R",
        "K800",
        "H7000",
        "DEKI",
        "TAKUMI",
        "K80",
        "S300"
    ],
    "BS":[
        "H2000",
        "K8000",
        "H8200",
        "UV21000",
        "H8008",
        "K2199",
        "K21XX",
        "H7001",
        "K800",
        "JR223"
    ],
    "CS":[
        "H2000",
        "H2800",
        "H8200",
        "HS9000",
        "KQ21XX",
        "JR2000",
        "Rapit",
        "Old_H2000",
        "Old_H8200",
        "Arban21000R",
        "K800",
        "H7001",
        "K8000",
        "H8000",
        "KQ2199",
        "JR223",
        "H2300",
        "AE86",
        "Deki3",
        "K80",
        "S300",
        "Yokohama",
        "S500"
    ],
    "RS":[
        "H2000",
        "Pano",
        "H8200",
        "Mu2000",
        "T50000",
        "T200",
        "DRC",
        "X200",
        "H4050",
        "H7011",
        "E233",
        "H2800",
        "HS9000",
        "KQ21XX",
        "JR2000",
        "Rapit",
        "Arban21000R",
        "K800",
        "H7001",
        "K8000",
        "H8000",
        "KQ2199",
        "JR223",
        "H2300",
        "AE86",
        "Deki3",
        "K80",
        "Yuri",
        "S300"
    ],
    "SS":[
        "H2000",
        "X200",
        "H4050",
        "H7011",
        "E233",
        "H8200",
        "TQ5050",
        "TQ5000",
        "TQ9001",
        "TQ300",
        "TQ8500",
        "Pano",
        "Mu2000",
        "T50000",
        "T200",
        "DRC",
        "H2800",
        "H9000",
        "KQ21XX",
        "JR2000",
        "Rapit",
        "K8000",
        "Arban21000R",
        "H8008",
        "KQ2199",
        "H2300",
        "JR223",
        "K800",
        "H7001",
        "K80",
        "Yuri",
        "AE86",
        "Deki",
        "MIZ1000",
        "KB1300",
    ]
}
const typeDict = {
    "0": "プレイヤー(0)",
    "1": "CPU(1)",
    "2": "どっちでも(2)",
    "3": "ゴール(3)",
    "4": "ゴール時のイベント(4)",
    "5": "デフォルトイベント(5)",
    "6": "バトル専用イベント(6)",
}

const railInfoList = {}
const fvtList = {}

async function readTextFile(path) {
    const cacheName = 'script-cache-v1';

    try {
        const cache = await caches.open(cacheName);
        let res = await cache.match(path);
        if (!res) {
            res = await fetch(path);
            if (!res.ok) {
                throw new Error(`${path} パス読込エラー(status: ${res.status})。リフレッシュしてください`);
            }
            await cache.put(path, res.clone())
        }
        return await res.text();
    } catch (error) {
        throw error;
    }
}

async function processRailList() {
    try {
        const railListPath = "./RAILList.txt";
        const railListText = await readTextFile(railListPath);
        const allRailPathList = railListText.split('\n')
                            .map(path => path.trim())
                            .filter(path => path !== "");
        for (const path of allRailPathList) {
            const text = await readTextFile(path);
            makeRailList(path, text);
        }
    } catch (error) {
        writeError(error.stack);
        throw error;
    }
}

function makeRailList(path, text) {
    const fileSplitList = path.split(/[\\/]/);
    const filename = fileSplitList[fileSplitList.length - 1];
    const basename = filename.split("_")[0];
    const series = fileSplitList[2];
    const pdfPath = `./graph/${series}/${basename}.pdf`;

    const info = {}
    info["railInfo"] = setRailInfo(series, text);
    info["series"] = series
    info["trainIndexList"] = trainIndexList[series];
    info["pdfPath"] = pdfPath;

    railInfoList[basename] = info;
    makeRailOption(basename, series);
}

function setRailInfo(series, text) {
    const railInfo = {}
    railInfo["comicList"] = {
        "num": [],
        "type": [],
        "railNo": []
    }
    railInfo["scriptList"] = {}
    railInfo["headerInfoList"] = {}

    const railTextList = text.split('\n')
                        .map(path => path.trim())
                        .filter(path => path !== "");

    let comicNum = 0;
    let cmdList = []
    for (let i = 0; i < railTextList.length; i++) {
        // \tで分ける
        const cols = railTextList[i].split("\t");
        // comic scriptのタイトル行
        if (cols[0] == "comicTitle") {
            comicNum = cols[1];
            railInfo["comicList"]["num"].push(cols[1]);
            railInfo["comicList"]["type"].push(cols[2]);
            railInfo["comicList"]["railNo"].push(cols[3]);
            railInfo["scriptList"][comicNum] = [];
            railInfo["headerInfoList"][comicNum] = {};
            railInfo["headerInfoList"][comicNum]["imgList"] = [];
            railInfo["headerInfoList"][comicNum]["seList"] = [];
            railInfo["headerInfoList"][comicNum]["bgmList"] = [];
        }
        // imgListの場合
        else if (cols[0] == "imgList") {
            for (let j = 1; j < cols.length; j++) {
                railInfo["headerInfoList"][comicNum]["imgList"].push(cols[j]);
            }
        }
        // seListの場合
        else if (cols[0] == "seList") {
            for (let j = 1; j < cols.length; j++) {
                railInfo["headerInfoList"][comicNum]["seList"].push(cols[j]);
            }
        }
        // bgmListの場合
        else if (cols[0] == "bgmList") {
            for (let j = 1; j < cols.length; j++) {
                railInfo["headerInfoList"][comicNum]["bgmList"].push(cols[j]);
            }
        }
        // その他はコミックスクリプト
        else {
            for (let j = 0; j < cols.length; j++) {
                cmdList.push({
                    "info":cols[j],
                    "numberMeaning":setNumerMeaning(series, trainIndexList[series], railInfo["headerInfoList"], comicNum, cols, cols[0], j)
                });
            }
            railInfo["scriptList"][comicNum].push(cmdList);
            cmdList = []
        }
    }
    return railInfo;
}

function makeRailOption(basename, series) {
    const select = document.getElementById("select");
    const lastOption = select.lastElementChild;
    const prevSeries = lastOption.dataset.series;
    if (prevSeries != undefined && prevSeries != series) {
        select.innerHTML += safeHtml`
            <option disabled data-series="${series}">---</option>
        `;
    }
    select.innerHTML += safeHtml`
        <option value="${basename}" data-series="${series}">${basename}</option>
    `;
}

function setNumerMeaning(series, trainList, headerInfoList, comicNum, cmdList, cmd, idx){
    let index = Number(cmdList[idx]);
    if (cmd == "CHK_TRAIN_TYPE" && idx == 2) {
        return `【${series}】${trainList[index]}`;
    } else if (cmd == "PlayComicBGM" && idx == 1) {
        return headerInfoList[comicNum]["bgmList"][index];
    } else if (cmd == "SetComic" && idx == 2) {
        return headerInfoList[comicNum]["imgList"][index];
    } else if (cmd == "PlayComicSE" && idx == 1) {
        return headerInfoList[comicNum]["seList"][index];
    } else if (cmd == "PLAY_SCRIPT_BGM" && idx == 2) {
        return headerInfoList[Number(cmdList[1])]["bgmList"][index];
    } else if (cmd == "FTV_Play" && idx == 1) {
        if (series == "SS") {
            index += 50000;
        }
        return fvtList[Number(index)];
    } else if (cmd == "FTV_NEXT_PROC" && idx == 1) {
        if (series == "SS") {
            index += 50000;
        }
        return fvtList[Number(index)];
    } else if (cmd == "FTV_PLAY_AND_PREV" && idx == 1) {
        return fvtList[Number(index)];
    } else if (cmd == "SET_MIKOSHI" && idx == 1) {
        return headerInfoList[comicNum]["imgList"][index];
    } else if (cmd == "BODY_AUDIO_PLAY" && idx == 2) {
        return headerInfoList[comicNum]["seList"][index];
    } else if (cmd == "PLAY_SCRIPT_BGM_TIME" && idx == 2) {
        return headerInfoList[Number(cmdList[1])]["bgmList"][index];
    }
    return "";
}

async function processFvt() {
    const fvtPath = "./fvt.txt";
    const fvtText = await readTextFile(fvtPath);
    setFvtInfo(fvtText);
}

function setFvtInfo(text) {
    const fvtTextList = text.split('\n')
                        .map(path => path.trim())
                        .filter(path => path !== "");
    for (let i = 0; i < fvtTextList.length; i++) {
        // \tで分ける
        const cols = fvtTextList[i].split("\t");
        const fvtNum = Number(cols[0]);
        fvtList[fvtNum] = cols[1].replaceAll(/<br>/gi, "\n");
    }
}

function readAllFile() {
    processRailList();
    processFvt();
}

function makeComicNumTable(railNum) {
    const railTable = document.getElementById("railNo");
    const railInfo = railInfoList[railNum];
    const comicNumCount = railInfo.railInfo.comicList.num.length;
    const railTitle = safeHtml`
        <th colspan="${comicNumCount + 1}">${railNum}</th>
    `;
    const pdfTitle = safeHtml`
        <th colspan="${comicNumCount + 1}"><a href="${railInfo.pdfPath}" target="_blank">PDFファイルで流れを見る</a></th>
    `;
    const numData = railInfo.railInfo.comicList.num.map(num => safeHtml`
        <td class="comicList comic-num" onclick="setScriptTable(${num}, this)">${num.padStart(3, "0")}</td>
    `);
    const typeData = railInfo.railInfo.comicList.type.map(type => safeHtml`
        <td class="comicList">${typeDict[type]}</td>
    `);
    const railNoData = railInfo.railInfo.comicList.railNo.map(railNo => safeHtml`
        <td class="comicList">${railNo}</td>
    `);

    const railTableData = safeHtml`
        <tr>${railTitle}</tr>
        <tr>${pdfTitle}</tr>
        <tr>
            <th class="comicTitle">COMIC</th>
            ${numData}
        </tr>
        <tr>
            <th class="comicTitle">タイプ</th>
            ${typeData}
        </tr>
        <tr>
            <th class="comicTitle">レール番号</th>
            ${railNoData}
        </tr>
    `;

    railTable.innerHTML = railTableData;
    document.getElementById("script").innerHTML = "";
}

function setScriptTable(num, element) {
    createScriptTable(num, element);
    makeTooptip();
}

function createScriptTable(num, element) {
    const comicNumItems = document.querySelectorAll(".comic-num");
    comicNumItems.forEach(item => item.classList.remove("active"));
    element.classList.add("active");

    const select = document.getElementById("select");
    const railNum = select.value;
    const railInfo = railInfoList[railNum];
    const scriptInfoList = railInfo.railInfo.scriptList[num];
    const dataRows = scriptInfoList.map(scriptInfo => {
        const dataRow = scriptInfo.map((cmd, index) =>
            index == 0 ?
            safeHtml`
                <td class="scriptList cmd-name cmd-property">${cmd.info}</td>
            ` :
            `${cmd.numberMeaning}` != "" ?
                safeHtml`
                    <td class="scriptList cmd-param cmd-property" data-title="${cmd.numberMeaning}">
                        ${cmd.info}
                    </td>
                ` :
                safeHtml`
                    <td class="scriptList">${cmd.info}</td>
                `
        );
        return safeHtml`<tr>${dataRow}</tr>`.toString();
    }).join("");

    document.getElementById("script").innerHTML = dataRows;
}

function makeTooptip() {
    const cmdNameItems = document.querySelectorAll(".cmd-name");
    const cmdParamItems = document.querySelectorAll(".cmd-param");
    const tooltip = document.getElementById('custom-tooltip');

    cmdNameItems.forEach(item => {
        item.addEventListener('mouseenter', (event) => {
            const description = CMD[event.target.textContent].description.replaceAll("<br>", "\n");
            tooltip.textContent = description;
            tooltip.classList.add("active");
        });

        item.addEventListener('mousemove', (event) => {
            const offsetX = 20;
            const offsetY = 20;

            tooltip.style.left = `${event.pageX + offsetX}px`;
            tooltip.style.top = `${event.pageY + offsetY}px`;
        });

        item.addEventListener('mouseleave', () => {
            tooltip.textContent = "";
            tooltip.classList.remove("active");
        });
    });

    cmdParamItems.forEach(item => {
        item.addEventListener('mouseenter', (event) => {
            const title = event.target.dataset.title;
            tooltip.textContent = title;
            tooltip.classList.add("active");
        });

        item.addEventListener('mousemove', (event) => {
            const offsetX = 20;
            const offsetY = 20;

            tooltip.style.left = `${event.pageX + offsetX}px`;
            tooltip.style.top = `${event.pageY + offsetY}px`;
        });

        item.addEventListener('mouseleave', () => {
            tooltip.textContent = "";
            tooltip.classList.remove("active");
        });
    });
}

function writeError(error) {
    document.getElementById("errorDiv").textContent += error;
    document.getElementById("errorDiv").textContent += "\n";
}

function init() {
    document.getElementById("errorDiv").textContent = "";

    const select = document.getElementById("select");
    select.addEventListener("change", (event) => makeComicNumTable(event.target.value));

    readAllFile();
}

init();
