import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia

ApplicationWindow {
    id: window
    visible: true
    width: 1280
    height: 800
    title: "BH Replay Studio"
    color: "#0b0f1a"

    property color colorPanel: "#141a2a"
    property color colorAccent: "#f5a623"
    property color colorText: "#e6e9f2"
    property color colorMuted: "#9aa3b2"

    header: ToolBar {
        background: Rectangle { color: window.colorPanel }
        RowLayout {
            anchors.fill: parent
            Label {
                text: "BH Replay Studio"
                color: window.colorAccent
                font.pixelSize: 20
                font.bold: true
                Layout.leftMargin: 16
            }
            Item { Layout.fillWidth: true }
            TabBar {
                id: tabBar
                TabButton { text: "Biblioteca" }
                TabButton { text: "Visor" }
                TabButton { text: "Export" }
                TabButton { text: "Teatro" }
            }
        }
    }

    StackLayout {
        anchors.fill: parent
        currentIndex: tabBar.currentIndex

        // Biblioteca
        RowLayout {
            spacing: 8
            anchors.margins: 8
            ListView {
                id: listView
                Layout.fillWidth: true
                Layout.fillHeight: true
                model: libraryModel
                clip: true
                spacing: 2
                delegate: Rectangle {
                    width: listView.width
                    height: 44
                    color: ListView.isCurrentItem ? "#1f2a44" : (index % 2 === 0 ? "#101525" : "#0b0f1a")
                    MouseArea {
                        anchors.fill: parent
                        onClicked: {
                            listView.currentIndex = index
                            libraryModel.selectReplay(model.path)
                            tabBar.currentIndex = 1
                        }
                        onDoubleClicked: {
                            if (model.path) appController.playAndRecord(model.path, 60)
                        }
                    }
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 6
                        Text { text: model.stageName; color: window.colorText; Layout.preferredWidth: 160 }
                        Text { text: model.playlistName; color: window.colorMuted; Layout.preferredWidth: 140 }
                        Text { text: model.players; color: window.colorText; Layout.fillWidth: true; elide: Text.ElideRight }
                        Text { text: (model.lengthMs / 1000).toFixed(0) + "s"; color: window.colorMuted; Layout.preferredWidth: 50 }
                    }
                }
            }
            Rectangle {
                Layout.preferredWidth: 360
                Layout.fillHeight: true
                color: window.colorPanel
                radius: 12
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8
                    Text { text: "Match Card"; color: window.colorAccent; font.pixelSize: 18; font.bold: true }
                    Text { text: "Escenario: " + (libraryModel.selected.stage || ""); color: window.colorText }
                    Text { text: "Modo: " + (libraryModel.selected.playlist || ""); color: window.colorText }
                    Text { text: "Reglas: " + (libraryModel.selected.rules || ""); color: window.colorMuted; wrapMode: Text.Wrap }
                    Text { text: "Resultado: " + (libraryModel.selected.result || ""); color: window.colorText }
                    Text { text: "Duración: " + ((libraryModel.selected.lengthMs || 0) / 1000).toFixed(0) + "s"; color: window.colorMuted }
                    Button {
                        text: "Cargar timeline"
                        onClicked: { if (libraryModel.selected.path) timelineModel.load(libraryModel.selected.path) }
                    }
                    Text { text: "Estadísticas:"; color: window.colorAccent; font.bold: true }
                    Repeater {
                        model: libraryModel.selected.stats || []
                        delegate: Text {
                            text: modelData.name + " — APM " + modelData.apm + " | atq " + modelData.attacks + " | esq " + modelData.dodges + " | saltos " + modelData.jumps + " | muertes " + modelData.deaths
                            color: window.colorMuted
                            font.pixelSize: 12
                        }
                    }
                    Repeater {
                        model: libraryModel.selected.players || []
                        delegate: Text {
                            text: modelData.name + " — " + modelData.legends + (modelData.isBot ? " (bot)" : "")
                            color: window.colorText
                            font.pixelSize: 13
                        }
                    }
                    Item { Layout.fillHeight: true }
                }
            }
        }

        // Visor
        ColumnLayout {
            spacing: 8
            anchors.margins: 8
            Text { text: "Timeline (inputs, muertes, stocks)"; color: window.colorAccent; font.pixelSize: 18; font.bold: true; Layout.leftMargin: 8 }
            ListView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                model: timelineModel
                clip: true
                delegate: Text {
                    text: model.timestamp + "ms " + model.player + ": " + model.action
                    color: window.colorText
                    font.pixelSize: 12
                    leftPadding: 8
                }
            }
        }

        // Export
        ColumnLayout {
            spacing: 12
            anchors.margins: 16
            Text { text: "Exportar clip «Cine»"; color: window.colorAccent; font.pixelSize: 18; font.bold: true }
            Button {
                text: "Exportar Cine (5s)"
                onClicked: {
                    var p = appController.exportCine("/tmp/cine.mp4")
                    if (!p.startsWith("ERROR")) { appController.setVideoPath(p); tabBar.currentIndex = 3 }
                }
            }
            Button {
                text: "Copiar replay y abrir Brawlhalla"
                onClicked: { if (libraryModel.selected.path) appController.playInBrawlhalla(libraryModel.selected.path) }
            }
            TextField {
                id: durationField
                text: "60"
                placeholderText: "Duración (s)"
                validator: IntValidator { bottom: 1; top: 3600 }
            }
            Button {
                text: "Grabar gameplay"
                onClicked: appController.recordGameplay(parseInt(durationField.text) || 60)
            }
            Button {
                text: "Reproducir en Brawlhalla y grabar"
                onClicked: { if (libraryModel.selected.path) appController.playAndRecord(libraryModel.selected.path, parseInt(durationField.text) || 60) }
            }
            Button {
                text: "Grabar últimas 10 replays"
                onClicked: appController.recordLastN(10, parseInt(durationField.text) || 60)
            }
            Text {
                id: progressText
                text: ""
                color: window.colorMuted
                wrapMode: Text.Wrap
            }
            Connections {
                target: appController
                function onProgressMessage(msg) { progressText.text = msg }
            }
            Button {
                text: "Abrir en Brawlhalla"
                onClicked: appController.openBrawlhalla()
            }
            Text { text: "El clip se guarda como MP4 H.264 (motion graphics)."; color: window.colorMuted }
        }

        // Teatro
        ColumnLayout {
            spacing: 12
            anchors.margins: 16
            Text { text: "Teatro"; color: window.colorAccent; font.pixelSize: 18; font.bold: true }
            MediaPlayer { id: player; source: appController.videoPath ? "file://" + appController.videoPath : ""; videoOutput: videoOut }
            VideoOutput { id: videoOut; Layout.fillWidth: true; Layout.fillHeight: true }
            RowLayout {
                Button { text: "Play"; onClicked: player.play() }
                Button { text: "Pause"; onClicked: player.pause() }
                Button { text: "Stop"; onClicked: player.stop() }
            }
        }
    }

    Text {
        anchors.centerIn: parent
        visible: libraryModel.rowCount() === 0
        text: "Sin replays indexados. Pulsá «Escanear» en Biblioteca."
        color: window.colorMuted
        font.pixelSize: 18
    }
}

