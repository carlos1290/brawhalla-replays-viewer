import QtQuick
import QtQuick.Controls

Button {
    background: Rectangle {
        color: parent.pressed ? "#d98e1c" : "#f5a623"
        radius: 8
    }
    contentItem: Text {
        text: parent.text
        color: "#0b0f1a"
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        font.bold: true
    }
}
