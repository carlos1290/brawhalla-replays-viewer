import QtQuick
import QtQuick.Window

Window {
    visible: true
    width: 1920
    height: 1080
    color: "#0b0f1a"

    Text {
        anchors.centerIn: parent
        text: "BH Replay Studio"
        color: "#f5a623"
        font.pixelSize: 72
        font.bold: true
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 80
        text: "Clip Cine"
        color: "#e6e9f2"
        font.pixelSize: 36
    }
}

